#![no_std]
#![allow(deprecated)]

use soroban_sdk::{
    contract, contracterror, contractimpl, contracttype, symbol_short, Address, BytesN, Env,
    Symbol,
};

const INSTANCE_BUMP_THRESHOLD: u32 = 17_280;
const INSTANCE_BUMP_AMOUNT: u32 = 518_400;
const PERSISTENT_BUMP_THRESHOLD: u32 = 17_280;
const PERSISTENT_BUMP_AMOUNT: u32 = 1_036_800;

#[contracterror]
#[derive(Copy, Clone, Debug, Eq, PartialEq, PartialOrd, Ord)]
#[repr(u32)]
pub enum VerificationError {
    AlreadyInitialized = 1,
    NotInitialized = 2,
    ContractPaused = 3,
    VerifierNotAuthorized = 4,
    CommitmentAlreadyExists = 5,
    CommitmentNotFound = 6,
    CaseAlreadyExists = 7,
    CaseNotFound = 8,
    InvalidLossBps = 9,
    SelfVerificationForbidden = 10,
    CaseAlreadyDisputed = 11,
    CaseNotDisputed = 12,
    InvalidDecision = 13,
}

#[contracttype]
#[derive(Copy, Clone, Debug, Eq, PartialEq)]
pub enum VerificationDecision {
    Pending = 0,
    Approved = 1,
    Rejected = 2,
    NeedsMoreEvidence = 3,
    Disputed = 4,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct VerifierAccreditation {
    pub verifier: Address,
    pub accreditation_ref: Symbol,
    pub active: bool,
    pub authorized_ledger: u32,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct EvidenceCommitment {
    pub commitment_id: u64,
    pub project_id: u64,
    pub subject_type: Symbol,
    pub subject_id: u64,
    pub manifest_hash: BytesN<32>,
    pub schema_version: u32,
    pub submitter: Address,
    pub committed_ledger: u32,
    pub committed_timestamp: u64,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct VerificationRecord {
    pub case_id: u64,
    pub project_id: u64,
    pub commitment_id: u64,
    pub verifier: Address,
    pub decision: VerificationDecision,
    pub baseline_loss_bps: u32,
    pub achieved_loss_bps: u32,
    pub rationale_hash: BytesN<32>,
    pub decided_ledger: u32,
    pub disputed: bool,
    pub dispute_reason_hash: Option<BytesN<32>>,
    pub resolution_hash: Option<BytesN<32>>,
}

#[contracttype]
#[derive(Clone)]
pub enum DataKey {
    Admin,
    Paused,
    Verifier(Address),
    Commitment(u64),
    Verification(u64),
    CommitmentCount,
    VerificationCount,
}

fn require_admin(env: &Env) -> Result<Address, VerificationError> {
    let admin: Address = env
        .storage()
        .instance()
        .get(&DataKey::Admin)
        .ok_or(VerificationError::NotInitialized)?;
    admin.require_auth();
    Ok(admin)
}

fn require_not_paused(env: &Env) -> Result<(), VerificationError> {
    if env.storage().instance().get(&DataKey::Paused).unwrap_or(false) {
        return Err(VerificationError::ContractPaused);
    }
    Ok(())
}

fn bump_instance(env: &Env) {
    env.storage()
        .instance()
        .extend_ttl(INSTANCE_BUMP_THRESHOLD, INSTANCE_BUMP_AMOUNT);
}

fn bump_persistent(env: &Env, key: &DataKey) {
    env.storage()
        .persistent()
        .extend_ttl(key, PERSISTENT_BUMP_THRESHOLD, PERSISTENT_BUMP_AMOUNT);
}

/// AgriVerity Evidence Commitment & Independent Verification Registry.
/// Stores tamper-evident SHA-256 evidence manifests and independent verifier attestations.
/// Enforces verifier accreditation, verifier independence (no self-verification), and dispute freezes.
#[contract]
pub struct EvidenceVerificationRegistry;

#[contractimpl]
impl EvidenceVerificationRegistry {
    pub fn initialize(env: Env, admin: Address) -> Result<(), VerificationError> {
        if env.storage().instance().has(&DataKey::Admin) {
            return Err(VerificationError::AlreadyInitialized);
        }
        admin.require_auth();
        env.storage().instance().set(&DataKey::Admin, &admin);
        env.storage().instance().set(&DataKey::Paused, &false);
        env.storage().instance().set(&DataKey::CommitmentCount, &0u64);
        env.storage().instance().set(&DataKey::VerificationCount, &0u64);
        bump_instance(&env);
        env.events().publish((symbol_short!("init"),), admin);
        Ok(())
    }

    pub fn set_paused(env: Env, paused: bool) -> Result<(), VerificationError> {
        require_admin(&env)?;
        env.storage().instance().set(&DataKey::Paused, &paused);
        bump_instance(&env);
        Ok(())
    }

    pub fn authorize_verifier(
        env: Env,
        verifier: Address,
        accreditation_ref: Symbol,
    ) -> Result<VerifierAccreditation, VerificationError> {
        require_admin(&env)?;
        require_not_paused(&env)?;

        let rec = VerifierAccreditation {
            verifier: verifier.clone(),
            accreditation_ref,
            active: true,
            authorized_ledger: env.ledger().sequence(),
        };
        let key = DataKey::Verifier(verifier.clone());
        env.storage().persistent().set(&key, &rec);
        bump_persistent(&env, &key);
        bump_instance(&env);
        env.events().publish((symbol_short!("ver_auth"),), verifier);
        Ok(rec)
    }

    pub fn revoke_verifier(env: Env, verifier: Address) -> Result<(), VerificationError> {
        require_admin(&env)?;
        let key = DataKey::Verifier(verifier.clone());
        let mut rec: VerifierAccreditation = env
            .storage()
            .persistent()
            .get(&key)
            .ok_or(VerificationError::VerifierNotAuthorized)?;
        rec.active = false;
        env.storage().persistent().set(&key, &rec);
        bump_persistent(&env, &key);
        bump_instance(&env);
        env.events().publish((symbol_short!("ver_rev"),), verifier);
        Ok(())
    }

    pub fn is_authorized_verifier(env: Env, verifier: Address) -> bool {
        let key = DataKey::Verifier(verifier);
        match env.storage().persistent().get::<DataKey, VerifierAccreditation>(&key) {
            Some(rec) => rec.active,
            None => false,
        }
    }

    #[allow(clippy::too_many_arguments)]
    pub fn commit_evidence(
        env: Env,
        commitment_id: u64,
        project_id: u64,
        subject_type: Symbol,
        subject_id: u64,
        manifest_hash: BytesN<32>,
        schema_version: u32,
        submitter: Address,
    ) -> Result<EvidenceCommitment, VerificationError> {
        require_not_paused(&env)?;
        submitter.require_auth();

        let key = DataKey::Commitment(commitment_id);
        if env.storage().persistent().has(&key) {
            return Err(VerificationError::CommitmentAlreadyExists);
        }

        let record = EvidenceCommitment {
            commitment_id,
            project_id,
            subject_type: subject_type.clone(),
            subject_id,
            manifest_hash: manifest_hash.clone(),
            schema_version,
            submitter: submitter.clone(),
            committed_ledger: env.ledger().sequence(),
            committed_timestamp: env.ledger().timestamp(),
        };

        env.storage().persistent().set(&key, &record);
        bump_persistent(&env, &key);

        let count: u64 = env
            .storage()
            .instance()
            .get(&DataKey::CommitmentCount)
            .unwrap_or(0);
        env.storage()
            .instance()
            .set(&DataKey::CommitmentCount, &(count + 1));
        bump_instance(&env);

        env.events().publish(
            (symbol_short!("ev_comm"), commitment_id, project_id),
            (subject_type, subject_id, manifest_hash, submitter),
        );

        Ok(record)
    }

    pub fn get_commitment(env: Env, commitment_id: u64) -> Result<EvidenceCommitment, VerificationError> {
        env.storage()
            .persistent()
            .get(&DataKey::Commitment(commitment_id))
            .ok_or(VerificationError::CommitmentNotFound)
    }

    pub fn verify_manifest(
        env: Env,
        commitment_id: u64,
        expected_hash: BytesN<32>,
    ) -> Result<bool, VerificationError> {
        let commitment: EvidenceCommitment = env
            .storage()
            .persistent()
            .get(&DataKey::Commitment(commitment_id))
            .ok_or(VerificationError::CommitmentNotFound)?;
        Ok(commitment.manifest_hash == expected_hash)
    }

    #[allow(clippy::too_many_arguments)]
    pub fn record_verification(
        env: Env,
        case_id: u64,
        project_id: u64,
        commitment_id: u64,
        verifier: Address,
        decision: VerificationDecision,
        baseline_loss_bps: u32,
        achieved_loss_bps: u32,
        rationale_hash: BytesN<32>,
    ) -> Result<VerificationRecord, VerificationError> {
        require_not_paused(&env)?;
        verifier.require_auth();

        if !Self::is_authorized_verifier(env.clone(), verifier.clone()) {
            return Err(VerificationError::VerifierNotAuthorized);
        }
        if baseline_loss_bps > 10_000 || achieved_loss_bps > 10_000 {
            return Err(VerificationError::InvalidLossBps);
        }
        if matches!(decision, VerificationDecision::Pending | VerificationDecision::Disputed) {
            return Err(VerificationError::InvalidDecision);
        }

        let commitment: EvidenceCommitment = env
            .storage()
            .persistent()
            .get(&DataKey::Commitment(commitment_id))
            .ok_or(VerificationError::CommitmentNotFound)?;

        // Enforce verifier independence: submitter cannot verify their own evidence package
        if commitment.submitter == verifier {
            return Err(VerificationError::SelfVerificationForbidden);
        }

        let key = DataKey::Verification(case_id);
        if env.storage().persistent().has(&key) {
            return Err(VerificationError::CaseAlreadyExists);
        }

        let rec = VerificationRecord {
            case_id,
            project_id,
            commitment_id,
            verifier: verifier.clone(),
            decision,
            baseline_loss_bps,
            achieved_loss_bps,
            rationale_hash: rationale_hash.clone(),
            decided_ledger: env.ledger().sequence(),
            disputed: false,
            dispute_reason_hash: None,
            resolution_hash: None,
        };

        env.storage().persistent().set(&key, &rec);
        bump_persistent(&env, &key);

        let count: u64 = env
            .storage()
            .instance()
            .get(&DataKey::VerificationCount)
            .unwrap_or(0);
        env.storage()
            .instance()
            .set(&DataKey::VerificationCount, &(count + 1));
        bump_instance(&env);

        env.events().publish(
            (symbol_short!("ver_dec"), case_id, project_id),
            (verifier, decision, baseline_loss_bps, achieved_loss_bps, rationale_hash),
        );

        Ok(rec)
    }

    pub fn open_dispute(
        env: Env,
        case_id: u64,
        challenger: Address,
        reason_hash: BytesN<32>,
    ) -> Result<VerificationRecord, VerificationError> {
        require_not_paused(&env)?;
        challenger.require_auth();

        let key = DataKey::Verification(case_id);
        let mut rec: VerificationRecord = env
            .storage()
            .persistent()
            .get(&key)
            .ok_or(VerificationError::CaseNotFound)?;

        if rec.disputed {
            return Err(VerificationError::CaseAlreadyDisputed);
        }

        rec.disputed = true;
        rec.decision = VerificationDecision::Disputed;
        rec.dispute_reason_hash = Some(reason_hash.clone());
        env.storage().persistent().set(&key, &rec);
        bump_persistent(&env, &key);
        bump_instance(&env);

        env.events()
            .publish((symbol_short!("ver_disp"), case_id), (challenger, reason_hash));

        Ok(rec)
    }

    pub fn resolve_dispute(
        env: Env,
        case_id: u64,
        final_decision: VerificationDecision,
        resolution_hash: BytesN<32>,
    ) -> Result<VerificationRecord, VerificationError> {
        require_admin(&env)?;
        if matches!(final_decision, VerificationDecision::Pending | VerificationDecision::Disputed) {
            return Err(VerificationError::InvalidDecision);
        }

        let key = DataKey::Verification(case_id);
        let mut rec: VerificationRecord = env
            .storage()
            .persistent()
            .get(&key)
            .ok_or(VerificationError::CaseNotFound)?;

        if !rec.disputed {
            return Err(VerificationError::CaseNotDisputed);
        }

        rec.disputed = false;
        rec.decision = final_decision;
        rec.resolution_hash = Some(resolution_hash.clone());
        rec.decided_ledger = env.ledger().sequence();
        env.storage().persistent().set(&key, &rec);
        bump_persistent(&env, &key);
        bump_instance(&env);

        env.events().publish(
            (symbol_short!("ver_res"), case_id),
            (final_decision, resolution_hash),
        );

        Ok(rec)
    }

    pub fn get_verification(env: Env, case_id: u64) -> Result<VerificationRecord, VerificationError> {
        env.storage()
            .persistent()
            .get(&DataKey::Verification(case_id))
            .ok_or(VerificationError::CaseNotFound)
    }

    pub fn is_case_approved(env: Env, case_id: u64) -> bool {
        match env
            .storage()
            .persistent()
            .get::<DataKey, VerificationRecord>(&DataKey::Verification(case_id))
        {
            Some(rec) => !rec.disputed && rec.decision == VerificationDecision::Approved,
            None => false,
        }
    }

    pub fn counts(env: Env) -> (u64, u64) {
        let c = env
            .storage()
            .instance()
            .get(&DataKey::CommitmentCount)
            .unwrap_or(0);
        let v = env
            .storage()
            .instance()
            .get(&DataKey::VerificationCount)
            .unwrap_or(0);
        (c, v)
    }
}

