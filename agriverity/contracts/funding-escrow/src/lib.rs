#![no_std]
#![allow(deprecated)]

use soroban_sdk::{
    contract, contractclient, contracterror, contractimpl, contracttype, symbol_short, token,
    Address, BytesN, Env, Vec,
};

const INSTANCE_BUMP_THRESHOLD: u32 = 17_280;
const INSTANCE_BUMP_AMOUNT: u32 = 518_400;
const PERSISTENT_BUMP_THRESHOLD: u32 = 17_280;
const PERSISTENT_BUMP_AMOUNT: u32 = 1_036_800;

#[contracttype]
#[derive(Copy, Clone, Debug, Eq, PartialEq)]
pub enum ExternalVerificationDecision {
    Pending = 0,
    Approved = 1,
    Rejected = 2,
    NeedsMoreEvidence = 3,
    Disputed = 4,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ExternalVerificationRecord {
    pub case_id: u64,
    pub project_id: u64,
    pub commitment_id: u64,
    pub verifier: Address,
    pub decision: ExternalVerificationDecision,
    pub baseline_loss_bps: u32,
    pub achieved_loss_bps: u32,
    pub rationale_hash: BytesN<32>,
    pub decided_ledger: u32,
    pub disputed: bool,
    pub dispute_reason_hash: Option<BytesN<32>>,
    pub resolution_hash: Option<BytesN<32>>,
}

#[contractclient(name = "VerificationRegistryClient")]
pub trait VerificationRegistryInterface {
    fn get_verification(env: Env, case_id: u64) -> ExternalVerificationRecord;
}

#[contracterror]
#[derive(Copy, Clone, Debug, Eq, PartialEq, PartialOrd, Ord)]
#[repr(u32)]
pub enum EscrowError {
    AlreadyInitialized = 1,
    NotInitialized = 2,
    ContractPaused = 3,
    AgreementAlreadyExists = 4,
    AgreementNotFound = 5,
    MilestoneAlreadyExists = 6,
    MilestoneNotFound = 7,
    InvalidAmount = 8,
    InvalidThreshold = 9,
    InvalidRbfConfig = 10,
    NotAuthorizedApprover = 11,
    AlreadyApprovedBySigner = 12,
    InsufficientApprovals = 13,
    MilestoneAlreadyReleased = 14,
    MilestoneDisputed = 15,
    MilestoneNotDisputed = 16,
    InsufficientEscrowBalance = 17,
    VerificationNotApproved = 18,
    RbfThresholdNotMet = 19,
    DeadlineNotReached = 20,
    AgreementCancelled = 21,
    MismatchedBatchLengths = 22,
    NoRefundableBalance = 23,
    AlreadyRefunded = 24,
    MilestoneDeadlineExpired = 25,
    MissingVerificationCase = 26,
    Overflow = 27,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct FundingAgreement {
    pub agreement_id: u64,
    pub project_id: u64,
    pub funder: Address,
    pub implementer: Address,
    pub token: Address,
    pub total_budget: i128,
    pub funded_amount: i128,
    pub released_amount: i128,
    pub refunded_amount: i128,
    pub approval_threshold: u32,
    pub deadline_ledger: u32,
    pub rbf_enabled: bool,
    pub rbf_min_reduction_bps: u32,
    pub rbf_full_reduction_bps: u32,
    pub cancelled: bool,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Milestone {
    pub milestone_id: u64,
    pub recipient: Address,
    pub amount: i128,
    pub deadline_ledger: u32,
    pub verification_case_id: Option<u64>,
    pub is_rbf: bool,
    pub approvals: Vec<Address>,
    pub released: bool,
    pub released_amount: i128,
    pub disputed: bool,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct CreateAgreementParams {
    pub agreement_id: u64,
    pub project_id: u64,
    pub funder: Address,
    pub implementer: Address,
    pub token: Address,
    pub total_budget: i128,
    pub approval_threshold: u32,
    pub deadline_ledger: u32,
    pub rbf_enabled: bool,
    pub rbf_min_reduction_bps: u32,
    pub rbf_full_reduction_bps: u32,
}

#[contracttype]
#[derive(Clone)]
pub enum DataKey {
    Admin,
    Paused,
    VerificationContract,
    Agreement(u64),
    Approvers(u64),
    Milestone(u64, u64),
    Contribution(u64, Address),
    Contributors(u64),
    Refunded(u64, Address),
}

fn require_admin(env: &Env) -> Result<Address, EscrowError> {
    let admin: Address = env
        .storage()
        .instance()
        .get(&DataKey::Admin)
        .ok_or(EscrowError::NotInitialized)?;
    admin.require_auth();
    Ok(admin)
}

fn require_not_paused(env: &Env) -> Result<(), EscrowError> {
    if env.storage().instance().get(&DataKey::Paused).unwrap_or(false) {
        return Err(EscrowError::ContractPaused);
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

/// AgriVerity Funding Vault, Milestone Escrow, Results-Based Financing (RBF),
/// Cooperative Pool, and Batch Payout Controller using Stellar Asset Contracts (SAC).
#[contract]
pub struct FundingEscrow;

#[contractimpl]
impl FundingEscrow {
    pub fn initialize(
        env: Env,
        admin: Address,
        verification_contract: Address,
    ) -> Result<(), EscrowError> {
        if env.storage().instance().has(&DataKey::Admin) {
            return Err(EscrowError::AlreadyInitialized);
        }
        admin.require_auth();
        env.storage().instance().set(&DataKey::Admin, &admin);
        env.storage().instance().set(&DataKey::Paused, &false);
        env.storage()
            .instance()
            .set(&DataKey::VerificationContract, &verification_contract);
        bump_instance(&env);
        env.events()
            .publish((symbol_short!("init"),), (admin, verification_contract));
        Ok(())
    }

    pub fn set_paused(env: Env, paused: bool) -> Result<(), EscrowError> {
        require_admin(&env)?;
        env.storage().instance().set(&DataKey::Paused, &paused);
        bump_instance(&env);
        env.events().publish((symbol_short!("paused"),), paused);
        Ok(())
    }

    pub fn create_agreement(
        env: Env,
        params: CreateAgreementParams,
    ) -> Result<FundingAgreement, EscrowError> {
        require_not_paused(&env)?;
        params.funder.require_auth();

        if params.total_budget <= 0 {
            return Err(EscrowError::InvalidAmount);
        }
        if params.approval_threshold == 0 {
            return Err(EscrowError::InvalidThreshold);
        }
        if params.rbf_enabled
            && (params.rbf_full_reduction_bps == 0
                || params.rbf_full_reduction_bps > 10_000
                || params.rbf_min_reduction_bps > params.rbf_full_reduction_bps)
        {
            return Err(EscrowError::InvalidRbfConfig);
        }

        let key = DataKey::Agreement(params.agreement_id);
        if env.storage().persistent().has(&key) {
            return Err(EscrowError::AgreementAlreadyExists);
        }

        let agreement = FundingAgreement {
            agreement_id: params.agreement_id,
            project_id: params.project_id,
            funder: params.funder.clone(),
            implementer: params.implementer.clone(),
            token: params.token.clone(),
            total_budget: params.total_budget,
            funded_amount: 0,
            released_amount: 0,
            refunded_amount: 0,
            approval_threshold: params.approval_threshold,
            deadline_ledger: params.deadline_ledger,
            rbf_enabled: params.rbf_enabled,
            rbf_min_reduction_bps: params.rbf_min_reduction_bps,
            rbf_full_reduction_bps: params.rbf_full_reduction_bps,
            cancelled: false,
        };

        env.storage().persistent().set(&key, &agreement);
        bump_persistent(&env, &key);

        let mut approvers = Vec::new(&env);
        approvers.push_back(params.funder.clone());
        let appr_key = DataKey::Approvers(params.agreement_id);
        env.storage().persistent().set(&appr_key, &approvers);
        bump_persistent(&env, &appr_key);

        let contrib_list: Vec<Address> = Vec::new(&env);
        let cl_key = DataKey::Contributors(params.agreement_id);
        env.storage().persistent().set(&cl_key, &contrib_list);
        bump_persistent(&env, &cl_key);

        bump_instance(&env);

        env.events().publish(
            (symbol_short!("agr_new"), params.agreement_id, params.project_id),
            (params.funder, params.implementer, params.token, params.total_budget),
        );

        Ok(agreement)
    }

    pub fn add_approver(
        env: Env,
        agreement_id: u64,
        approver: Address,
    ) -> Result<(), EscrowError> {
        require_not_paused(&env)?;
        let agreement: FundingAgreement = env
            .storage()
            .persistent()
            .get(&DataKey::Agreement(agreement_id))
            .ok_or(EscrowError::AgreementNotFound)?;
        agreement.funder.require_auth();

        let key = DataKey::Approvers(agreement_id);
        let mut approvers: Vec<Address> = env
            .storage()
            .persistent()
            .get(&key)
            .unwrap_or_else(|| Vec::new(&env));
        if !approvers.contains(&approver) {
            approvers.push_back(approver.clone());
            env.storage().persistent().set(&key, &approvers);
            bump_persistent(&env, &key);
        }
        bump_instance(&env);
        env.events()
            .publish((symbol_short!("appr_add"), agreement_id), approver);
        Ok(())
    }

    /// Deposits funds into the escrow vault via Stellar Asset Contract (SAC).
    /// Supports both single-funder agreements and multi-contributor Cooperative Pools.
    pub fn fund_agreement(
        env: Env,
        agreement_id: u64,
        contributor: Address,
        amount: i128,
    ) -> Result<FundingAgreement, EscrowError> {
        require_not_paused(&env)?;
        contributor.require_auth();

        if amount <= 0 {
            return Err(EscrowError::InvalidAmount);
        }

        let key = DataKey::Agreement(agreement_id);
        let mut agreement: FundingAgreement = env
            .storage()
            .persistent()
            .get(&key)
            .ok_or(EscrowError::AgreementNotFound)?;
        if agreement.cancelled {
            return Err(EscrowError::AgreementCancelled);
        }

        let token_client = token::Client::new(&env, &agreement.token);
        token_client.transfer(&contributor, &env.current_contract_address(), &amount);

        agreement.funded_amount = agreement
            .funded_amount
            .checked_add(amount)
            .ok_or(EscrowError::Overflow)?;
        env.storage().persistent().set(&key, &agreement);
        bump_persistent(&env, &key);

        let ckey = DataKey::Contribution(agreement_id, contributor.clone());
        let prev: i128 = env.storage().persistent().get(&ckey).unwrap_or(0);
        let next = prev.checked_add(amount).ok_or(EscrowError::Overflow)?;
        env.storage().persistent().set(&ckey, &next);
        bump_persistent(&env, &ckey);

        let cl_key = DataKey::Contributors(agreement_id);
        let mut list: Vec<Address> = env
            .storage()
            .persistent()
            .get(&cl_key)
            .unwrap_or_else(|| Vec::new(&env));
        if !list.contains(&contributor) {
            list.push_back(contributor.clone());
            env.storage().persistent().set(&cl_key, &list);
            bump_persistent(&env, &cl_key);
        }

        bump_instance(&env);
        env.events().publish(
            (symbol_short!("esc_fund"), agreement_id),
            (contributor, amount, agreement.funded_amount),
        );
        Ok(agreement)
    }

    #[allow(clippy::too_many_arguments)]
    pub fn add_milestone(
        env: Env,
        agreement_id: u64,
        milestone_id: u64,
        recipient: Address,
        amount: i128,
        deadline_ledger: u32,
        verification_case_id: Option<u64>,
        is_rbf: bool,
    ) -> Result<Milestone, EscrowError> {
        require_not_paused(&env)?;
        if amount <= 0 {
            return Err(EscrowError::InvalidAmount);
        }
        let agreement: FundingAgreement = env
            .storage()
            .persistent()
            .get(&DataKey::Agreement(agreement_id))
            .ok_or(EscrowError::AgreementNotFound)?;
        if agreement.cancelled {
            return Err(EscrowError::AgreementCancelled);
        }
        agreement.funder.require_auth();

        if is_rbf && (!agreement.rbf_enabled || verification_case_id.is_none()) {
            return Err(EscrowError::MissingVerificationCase);
        }

        let mkey = DataKey::Milestone(agreement_id, milestone_id);
        if env.storage().persistent().has(&mkey) {
            return Err(EscrowError::MilestoneAlreadyExists);
        }

        let milestone = Milestone {
            milestone_id,
            recipient: recipient.clone(),
            amount,
            deadline_ledger,
            verification_case_id,
            is_rbf,
            approvals: Vec::new(&env),
            released: false,
            released_amount: 0,
            disputed: false,
        };
        env.storage().persistent().set(&mkey, &milestone);
        bump_persistent(&env, &mkey);
        bump_instance(&env);

        env.events().publish(
            (symbol_short!("ms_add"), agreement_id, milestone_id),
            (recipient, amount, is_rbf),
        );
        Ok(milestone)
    }

    pub fn approve_milestone(
        env: Env,
        agreement_id: u64,
        milestone_id: u64,
        approver: Address,
    ) -> Result<Milestone, EscrowError> {
        require_not_paused(&env)?;
        approver.require_auth();

        let approvers: Vec<Address> = env
            .storage()
            .persistent()
            .get(&DataKey::Approvers(agreement_id))
            .ok_or(EscrowError::AgreementNotFound)?;
        if !approvers.contains(&approver) {
            return Err(EscrowError::NotAuthorizedApprover);
        }

        let mkey = DataKey::Milestone(agreement_id, milestone_id);
        let mut milestone: Milestone = env
            .storage()
            .persistent()
            .get(&mkey)
            .ok_or(EscrowError::MilestoneNotFound)?;

        if milestone.released {
            return Err(EscrowError::MilestoneAlreadyReleased);
        }
        if milestone.disputed {
            return Err(EscrowError::MilestoneDisputed);
        }
        if milestone.approvals.contains(&approver) {
            return Err(EscrowError::AlreadyApprovedBySigner);
        }

        milestone.approvals.push_back(approver.clone());
        env.storage().persistent().set(&mkey, &milestone);
        bump_persistent(&env, &mkey);
        bump_instance(&env);

        env.events().publish(
            (symbol_short!("ms_appr"), agreement_id, milestone_id),
            (approver, milestone.approvals.len()),
        );
        Ok(milestone)
    }

    pub fn dispute_milestone(
        env: Env,
        agreement_id: u64,
        milestone_id: u64,
        actor: Address,
    ) -> Result<Milestone, EscrowError> {
        require_not_paused(&env)?;
        actor.require_auth();

        let mkey = DataKey::Milestone(agreement_id, milestone_id);
        let mut milestone: Milestone = env
            .storage()
            .persistent()
            .get(&mkey)
            .ok_or(EscrowError::MilestoneNotFound)?;
        if milestone.released {
            return Err(EscrowError::MilestoneAlreadyReleased);
        }

        milestone.disputed = true;
        env.storage().persistent().set(&mkey, &milestone);
        bump_persistent(&env, &mkey);
        bump_instance(&env);

        env.events().publish(
            (symbol_short!("ms_disp"), agreement_id, milestone_id),
            actor,
        );
        Ok(milestone)
    }

    pub fn resolve_milestone_dispute(
        env: Env,
        agreement_id: u64,
        milestone_id: u64,
        clear_dispute: bool,
    ) -> Result<Milestone, EscrowError> {
        require_admin(&env)?;
        let mkey = DataKey::Milestone(agreement_id, milestone_id);
        let mut milestone: Milestone = env
            .storage()
            .persistent()
            .get(&mkey)
            .ok_or(EscrowError::MilestoneNotFound)?;
        if !milestone.disputed {
            return Err(EscrowError::MilestoneNotDisputed);
        }

        milestone.disputed = !clear_dispute;
        env.storage().persistent().set(&mkey, &milestone);
        bump_persistent(&env, &mkey);
        bump_instance(&env);

        env.events().publish(
            (symbol_short!("ms_res"), agreement_id, milestone_id),
            clear_dispute,
        );
        Ok(milestone)
    }

    /// Releases milestone funds after enforcing multi-party approvals, optional cross-contract
    /// independent verification, and optional graduated Results-Based Financing (RBF) payout math.
    pub fn release_milestone(
        env: Env,
        agreement_id: u64,
        milestone_id: u64,
    ) -> Result<i128, EscrowError> {
        require_not_paused(&env)?;

        let akey = DataKey::Agreement(agreement_id);
        let mut agreement: FundingAgreement = env
            .storage()
            .persistent()
            .get(&akey)
            .ok_or(EscrowError::AgreementNotFound)?;
        if agreement.cancelled {
            return Err(EscrowError::AgreementCancelled);
        }

        let mkey = DataKey::Milestone(agreement_id, milestone_id);
        let mut milestone: Milestone = env
            .storage()
            .persistent()
            .get(&mkey)
            .ok_or(EscrowError::MilestoneNotFound)?;

        if milestone.released {
            return Err(EscrowError::MilestoneAlreadyReleased);
        }
        if milestone.disputed {
            return Err(EscrowError::MilestoneDisputed);
        }
        if milestone.deadline_ledger > 0 && env.ledger().sequence() > milestone.deadline_ledger {
            return Err(EscrowError::MilestoneDeadlineExpired);
        }
        if milestone.approvals.len() < agreement.approval_threshold {
            return Err(EscrowError::InsufficientApprovals);
        }

        let mut payout_amount = milestone.amount;

        // Cross-contract independent verification & Results-Based Financing (RBF) enforcement
        if let Some(case_id) = milestone.verification_case_id {
            let ver_addr: Address = env
                .storage()
                .instance()
                .get(&DataKey::VerificationContract)
                .ok_or(EscrowError::NotInitialized)?;
            let ver_client = VerificationRegistryClient::new(&env, &ver_addr);
            let ver_rec = ver_client.get_verification(&case_id);

            if ver_rec.disputed || ver_rec.decision != ExternalVerificationDecision::Approved {
                return Err(EscrowError::VerificationNotApproved);
            }

            if milestone.is_rbf {
                let reduction_bps = ver_rec
                    .baseline_loss_bps
                    .saturating_sub(ver_rec.achieved_loss_bps);
                if reduction_bps < agreement.rbf_min_reduction_bps {
                    return Err(EscrowError::RbfThresholdNotMet);
                }
                if reduction_bps < agreement.rbf_full_reduction_bps {
                    // Graduated partial payout proportional to verified loss reduction
                    payout_amount = milestone
                        .amount
                        .checked_mul(reduction_bps as i128)
                        .ok_or(EscrowError::Overflow)?
                        / (agreement.rbf_full_reduction_bps as i128);
                    if payout_amount <= 0 {
                        return Err(EscrowError::RbfThresholdNotMet);
                    }
                }
            }
        } else if milestone.is_rbf {
            return Err(EscrowError::MissingVerificationCase);
        }

        let available = agreement
            .funded_amount
            .checked_sub(agreement.released_amount)
            .and_then(|v| v.checked_sub(agreement.refunded_amount))
            .ok_or(EscrowError::Overflow)?;
        if payout_amount > available {
            return Err(EscrowError::InsufficientEscrowBalance);
        }

        // State mutation before external token transfer (checks-effects-interactions)
        milestone.released = true;
        milestone.released_amount = payout_amount;
        agreement.released_amount = agreement
            .released_amount
            .checked_add(payout_amount)
            .ok_or(EscrowError::Overflow)?;

        env.storage().persistent().set(&mkey, &milestone);
        bump_persistent(&env, &mkey);
        env.storage().persistent().set(&akey, &agreement);
        bump_persistent(&env, &akey);
        bump_instance(&env);

        let token_client = token::Client::new(&env, &agreement.token);
        token_client.transfer(
            &env.current_contract_address(),
            &milestone.recipient,
            &payout_amount,
        );

        env.events().publish(
            (symbol_short!("ms_rel"), agreement_id, milestone_id),
            (milestone.recipient, payout_amount, milestone.is_rbf),
        );

        Ok(payout_amount)
    }

    /// Executes an authorized batch payout to multiple farmers, cooperatives, suppliers, or verifiers.
    pub fn execute_batch_payout(
        env: Env,
        agreement_id: u64,
        recipients: Vec<Address>,
        amounts: Vec<i128>,
        reference_hash: BytesN<32>,
    ) -> Result<i128, EscrowError> {
        require_not_paused(&env)?;
        if recipients.len() != amounts.len() || recipients.is_empty() {
            return Err(EscrowError::MismatchedBatchLengths);
        }

        let akey = DataKey::Agreement(agreement_id);
        let mut agreement: FundingAgreement = env
            .storage()
            .persistent()
            .get(&akey)
            .ok_or(EscrowError::AgreementNotFound)?;
        if agreement.cancelled {
            return Err(EscrowError::AgreementCancelled);
        }
        agreement.funder.require_auth();

        let mut total: i128 = 0;
        for amt in amounts.iter() {
            if amt <= 0 {
                return Err(EscrowError::InvalidAmount);
            }
            total = total.checked_add(amt).ok_or(EscrowError::Overflow)?;
        }

        let available = agreement
            .funded_amount
            .checked_sub(agreement.released_amount)
            .and_then(|v| v.checked_sub(agreement.refunded_amount))
            .ok_or(EscrowError::Overflow)?;
        if total > available {
            return Err(EscrowError::InsufficientEscrowBalance);
        }

        agreement.released_amount = agreement
            .released_amount
            .checked_add(total)
            .ok_or(EscrowError::Overflow)?;
        env.storage().persistent().set(&akey, &agreement);
        bump_persistent(&env, &akey);
        bump_instance(&env);

        let token_client = token::Client::new(&env, &agreement.token);
        let self_addr = env.current_contract_address();
        for i in 0..recipients.len() {
            let recipient = recipients.get(i).unwrap();
            let amt = amounts.get(i).unwrap();
            token_client.transfer(&self_addr, &recipient, &amt);
        }

        env.events().publish(
            (symbol_short!("batch_py"), agreement_id),
            (recipients.len(), total, reference_hash),
        );

        Ok(total)
    }

    pub fn cancel_agreement(env: Env, agreement_id: u64) -> Result<(), EscrowError> {
        let akey = DataKey::Agreement(agreement_id);
        let mut agreement: FundingAgreement = env
            .storage()
            .persistent()
            .get(&akey)
            .ok_or(EscrowError::AgreementNotFound)?;
        agreement.funder.require_auth();
        agreement.cancelled = true;
        env.storage().persistent().set(&akey, &agreement);
        bump_persistent(&env, &akey);
        bump_instance(&env);
        env.events()
            .publish((symbol_short!("agr_canc"), agreement_id), agreement.funder);
        Ok(())
    }

    /// Refunds a contributor's proportional share of unspent escrow funds after cancellation or deadline.
    pub fn refund_contributor(
        env: Env,
        agreement_id: u64,
        contributor: Address,
    ) -> Result<i128, EscrowError> {
        contributor.require_auth();

        let akey = DataKey::Agreement(agreement_id);
        let mut agreement: FundingAgreement = env
            .storage()
            .persistent()
            .get(&akey)
            .ok_or(EscrowError::AgreementNotFound)?;

        if !agreement.cancelled && env.ledger().sequence() < agreement.deadline_ledger {
            return Err(EscrowError::DeadlineNotReached);
        }

        let rkey = DataKey::Refunded(agreement_id, contributor.clone());
        if env.storage().persistent().get(&rkey).unwrap_or(false) {
            return Err(EscrowError::AlreadyRefunded);
        }

        let contributed: i128 = env
            .storage()
            .persistent()
            .get(&DataKey::Contribution(agreement_id, contributor.clone()))
            .unwrap_or(0);
        if contributed <= 0 || agreement.funded_amount <= 0 {
            return Err(EscrowError::NoRefundableBalance);
        }

        let unspent_pool = agreement
            .funded_amount
            .checked_sub(agreement.released_amount)
            .ok_or(EscrowError::Overflow)?;
        if unspent_pool <= 0 {
            return Err(EscrowError::NoRefundableBalance);
        }

        let refund_amount = unspent_pool
            .checked_mul(contributed)
            .ok_or(EscrowError::Overflow)?
            / agreement.funded_amount;
        if refund_amount <= 0 {
            return Err(EscrowError::NoRefundableBalance);
        }

        env.storage().persistent().set(&rkey, &true);
        bump_persistent(&env, &rkey);

        agreement.refunded_amount = agreement
            .refunded_amount
            .checked_add(refund_amount)
            .ok_or(EscrowError::Overflow)?;
        env.storage().persistent().set(&akey, &agreement);
        bump_persistent(&env, &akey);
        bump_instance(&env);

        let token_client = token::Client::new(&env, &agreement.token);
        token_client.transfer(&env.current_contract_address(), &contributor, &refund_amount);

        env.events().publish(
            (symbol_short!("esc_ref"), agreement_id),
            (contributor, refund_amount),
        );
        Ok(refund_amount)
    }

    pub fn get_agreement(env: Env, agreement_id: u64) -> Result<FundingAgreement, EscrowError> {
        env.storage()
            .persistent()
            .get(&DataKey::Agreement(agreement_id))
            .ok_or(EscrowError::AgreementNotFound)
    }

    pub fn get_milestone(
        env: Env,
        agreement_id: u64,
        milestone_id: u64,
    ) -> Result<Milestone, EscrowError> {
        env.storage()
            .persistent()
            .get(&DataKey::Milestone(agreement_id, milestone_id))
            .ok_or(EscrowError::MilestoneNotFound)
    }

    pub fn get_contribution(env: Env, agreement_id: u64, contributor: Address) -> i128 {
        env.storage()
            .persistent()
            .get(&DataKey::Contribution(agreement_id, contributor))
            .unwrap_or(0)
    }

    pub fn get_contributors(env: Env, agreement_id: u64) -> Vec<Address> {
        env.storage()
            .persistent()
            .get(&DataKey::Contributors(agreement_id))
            .unwrap_or_else(|| Vec::new(&env))
    }

    pub fn get_approvers(env: Env, agreement_id: u64) -> Vec<Address> {
        env.storage()
            .persistent()
            .get(&DataKey::Approvers(agreement_id))
            .unwrap_or_else(|| Vec::new(&env))
    }
}

#[cfg(test)]
mod test {
    use super::*;
    use agriverity_evidence_verification::{
        EvidenceVerificationRegistry, EvidenceVerificationRegistryClient, VerificationDecision,
    };
    use soroban_sdk::testutils::{Address as _, Ledger};
    use soroban_sdk::token::StellarAssetClient;

    struct Harness<'a> {
        env: Env,
        escrow: FundingEscrowClient<'a>,
        verifier_reg: EvidenceVerificationRegistryClient<'a>,
        token_addr: Address,
        token: token::Client<'a>,
        _token_admin: StellarAssetClient<'a>,
        _admin: Address,
        funder: Address,
        implementer: Address,
        verifier: Address,
        coop_member: Address,
    }

    fn setup() -> Harness<'static> {
        let env = Env::default();
        env.mock_all_auths();

        let admin = Address::generate(&env);
        let funder = Address::generate(&env);
        let implementer = Address::generate(&env);
        let verifier = Address::generate(&env);
        let coop_member = Address::generate(&env);
        let token_issuer = Address::generate(&env);

        let sac = env.register_stellar_asset_contract_v2(token_issuer);
        let token_addr = sac.address();
        let token = token::Client::new(&env, &token_addr);
        let token_admin = StellarAssetClient::new(&env, &token_addr);
        token_admin.mint(&funder, &10_000_000);
        token_admin.mint(&coop_member, &5_000_000);

        let ver_id = env.register(EvidenceVerificationRegistry, ());
        let verifier_reg = EvidenceVerificationRegistryClient::new(&env, &ver_id);
        verifier_reg.initialize(&admin);
        verifier_reg.authorize_verifier(&verifier, &symbol_short!("ISO17020"));

        let escrow_id = env.register(FundingEscrow, ());
        let escrow = FundingEscrowClient::new(&env, &escrow_id);
        escrow.initialize(&admin, &ver_id);

        Harness {
            env,
            escrow,
            verifier_reg,
            token_addr,
            token,
            _token_admin: token_admin,
            _admin: admin,
            funder,
            implementer,
            verifier,
            coop_member,
        }
    }

    #[test]
    fn end_to_end_graduated_rbf_and_multi_party_escrow() {
        let h = setup();

        // Create agreement requiring 2-of-2 approvals, RBF min 400 bps (4%), full 1000 bps (10%)
        h.escrow.create_agreement(&CreateAgreementParams {
            agreement_id: 1,
            project_id: 101,
            funder: h.funder.clone(),
            implementer: h.implementer.clone(),
            token: h.token_addr.clone(),
            total_budget: 2_000_000,
            approval_threshold: 2,
            deadline_ledger: 50_000,
            rbf_enabled: true,
            rbf_min_reduction_bps: 400,
            rbf_full_reduction_bps: 1000,
        });
        h.escrow.add_approver(&1, &h.verifier);

        // Cooperative pooled funding: funder contributes 1.5M, coop_member contributes 0.5M
        h.escrow.fund_agreement(&1, &h.funder, &1_500_000);
        h.escrow.fund_agreement(&1, &h.coop_member, &500_000);
        assert_eq!(h.escrow.get_contribution(&1, &h.funder), 1_500_000);
        assert_eq!(h.escrow.get_contribution(&1, &h.coop_member), 500_000);

        // Commit evidence and record independent verification achieving 600 bps (6%) loss reduction
        // (baseline 18% = 1800 bps -> achieved 12% = 1200 bps => 600 bps / 1000 bps = 60% graduated RBF payout!)
        let digest = BytesN::from_array(&h.env, &[11u8; 32]);
        h.verifier_reg.commit_evidence(
            &1,
            &101,
            &symbol_short!("eval"),
            &1,
            &digest,
            &1,
            &h.implementer,
        );
        h.verifier_reg.record_verification(
            &1,
            &101,
            &1,
            &h.verifier,
            &VerificationDecision::Approved,
            &1800,
            &1200,
            &digest,
        );

        h.escrow.add_milestone(
            &1,
            &1,
            &h.implementer,
            &1_000_000,
            &40_000,
            &Some(1),
            &true,
        );

        // Single approval is insufficient
        h.escrow.approve_milestone(&1, &1, &h.funder);
        assert_eq!(
            h.escrow.try_release_milestone(&1, &1),
            Err(Ok(EscrowError::InsufficientApprovals))
        );

        // Duplicate vote by same approver blocked
        assert_eq!(
            h.escrow.try_approve_milestone(&1, &1, &h.funder),
            Err(Ok(EscrowError::AlreadyApprovedBySigner))
        );

        // Second approver approves -> graduated 60% payout = 600,000 released!
        h.escrow.approve_milestone(&1, &1, &h.verifier);
        let paid = h.escrow.release_milestone(&1, &1);
        assert_eq!(paid, 600_000);
        assert_eq!(h.token.balance(&h.implementer), 600_000);

        // Double release blocked
        assert_eq!(
            h.escrow.try_release_milestone(&1, &1),
            Err(Ok(EscrowError::MilestoneAlreadyReleased))
        );

        // After deadline, both pooled contributors receive proportional refund of remaining 1,400,000!
        h.env.ledger().with_mut(|li| li.sequence_number = 60_000);
        let ref_funder = h.escrow.refund_contributor(&1, &h.funder);
        let ref_coop = h.escrow.refund_contributor(&1, &h.coop_member);
        assert_eq!(ref_funder, 1_050_000); // 75% of 1,400,000
        assert_eq!(ref_coop, 350_000); // 25% of 1,400,000
        assert_eq!(
            h.escrow.try_refund_contributor(&1, &h.funder),
            Err(Ok(EscrowError::AlreadyRefunded))
        );
    }

    #[test]
    fn rejected_or_disputed_verification_blocks_payout() {
        let h = setup();
        h.escrow.create_agreement(&CreateAgreementParams {
            agreement_id: 2,
            project_id: 102,
            funder: h.funder.clone(),
            implementer: h.implementer.clone(),
            token: h.token_addr.clone(),
            total_budget: 1_000_000,
            approval_threshold: 1,
            deadline_ledger: 50_000,
            rbf_enabled: true,
            rbf_min_reduction_bps: 400,
            rbf_full_reduction_bps: 1000,
        });
        h.escrow.fund_agreement(&2, &h.funder, &1_000_000);

        let digest = BytesN::from_array(&h.env, &[22u8; 32]);
        h.verifier_reg.commit_evidence(
            &2,
            &102,
            &symbol_short!("eval"),
            &2,
            &digest,
            &1,
            &h.implementer,
        );
        h.verifier_reg.record_verification(
            &2,
            &102,
            &2,
            &h.verifier,
            &VerificationDecision::Rejected,
            &1800,
            &1700,
            &digest,
        );

        h.escrow.add_milestone(
            &2,
            &1,
            &h.implementer,
            &500_000,
            &40_000,
            &Some(2),
            &true,
        );
        h.escrow.approve_milestone(&2, &1, &h.funder);

        assert_eq!(
            h.escrow.try_release_milestone(&2, &1),
            Err(Ok(EscrowError::VerificationNotApproved))
        );
    }

    #[test]
    fn batch_payout_disburses_atomically() {
        let h = setup();
        let farmer1 = Address::generate(&env_from(&h));
        let farmer2 = Address::generate(&env_from(&h));

        h.escrow.create_agreement(&CreateAgreementParams {
            agreement_id: 3,
            project_id: 103,
            funder: h.funder.clone(),
            implementer: h.implementer.clone(),
            token: h.token_addr.clone(),
            total_budget: 1_000_000,
            approval_threshold: 1,
            deadline_ledger: 50_000,
            rbf_enabled: false,
            rbf_min_reduction_bps: 0,
            rbf_full_reduction_bps: 0,
        });
        h.escrow.fund_agreement(&3, &h.funder, &1_000_000);

        let mut recipients = Vec::new(&h.env);
        recipients.push_back(farmer1.clone());
        recipients.push_back(farmer2.clone());
        let mut amounts = Vec::new(&h.env);
        amounts.push_back(250_000);
        amounts.push_back(150_000);

        let ref_hash = BytesN::from_array(&h.env, &[77u8; 32]);
        let paid = h.escrow.execute_batch_payout(&3, &recipients, &amounts, &ref_hash);
        assert_eq!(paid, 400_000);
        assert_eq!(h.token.balance(&farmer1), 250_000);
        assert_eq!(h.token.balance(&farmer2), 150_000);

        // Over-spending remaining balance fails
        let mut too_much = Vec::new(&h.env);
        too_much.push_back(700_000);
        let mut single = Vec::new(&h.env);
        single.push_back(farmer1);
        assert_eq!(
            h.escrow.try_execute_batch_payout(&3, &single, &too_much, &ref_hash),
            Err(Ok(EscrowError::InsufficientEscrowBalance))
        );
    }

    fn env_from(h: &Harness) -> Env {
        h.env.clone()
    }

    #[test]
    fn rbf_below_min_blocked_and_dispute_expiry_pause_guards() {
        let h = setup();
        h.escrow.create_agreement(&CreateAgreementParams {
            agreement_id: 4,
            project_id: 104,
            funder: h.funder.clone(),
            implementer: h.implementer.clone(),
            token: h.token_addr.clone(),
            total_budget: 2_000_000,
            approval_threshold: 1,
            deadline_ledger: 50_000,
            rbf_enabled: true,
            rbf_min_reduction_bps: 400,
            rbf_full_reduction_bps: 1000,
        });
        h.escrow.fund_agreement(&4, &h.funder, &2_000_000);

        // Verification with only 200 bps reduction (< 400 bps min) -> RBF payout MUST fail!
        let digest = BytesN::from_array(&h.env, &[33u8; 32]);
        h.verifier_reg.commit_evidence(
            &4,
            &104,
            &symbol_short!("eval"),
            &4,
            &digest,
            &1,
            &h.implementer,
        );
        h.verifier_reg.record_verification(
            &4,
            &104,
            &4,
            &h.verifier,
            &VerificationDecision::Approved,
            &1800,
            &1600,
            &digest,
        );
        h.escrow.add_milestone(
            &4,
            &1,
            &h.implementer,
            &500_000,
            &40_000,
            &Some(4),
            &true,
        );
        h.escrow.approve_milestone(&4, &1, &h.funder);
        assert_eq!(
            h.escrow.try_release_milestone(&4, &1),
            Err(Ok(EscrowError::RbfThresholdNotMet))
        );

        // Verification with 1200 bps reduction (>= 1000 full) -> full 100% payout after dispute cleared!
        h.verifier_reg.record_verification(
            &5,
            &104,
            &4,
            &h.verifier,
            &VerificationDecision::Approved,
            &1800,
            &600,
            &digest,
        );
        h.escrow.add_milestone(
            &4,
            &2,
            &h.implementer,
            &500_000,
            &40_000,
            &Some(5),
            &true,
        );
        h.escrow.approve_milestone(&4, &2, &h.funder);

        // Disputing milestone freezes release
        h.escrow.dispute_milestone(&4, &2, &h.funder);
        assert_eq!(
            h.escrow.try_release_milestone(&4, &2),
            Err(Ok(EscrowError::MilestoneDisputed))
        );
        // Admin resolves dispute -> full 500,000 released!
        h.escrow.resolve_milestone_dispute(&4, &2, &true);
        assert_eq!(h.escrow.release_milestone(&4, &2), 500_000);

        // Emergency pause blocks new milestones
        h.escrow.set_paused(&true);
        assert_eq!(
            h.escrow.try_add_milestone(&4, &3, &h.implementer, &100_000, &40_000, &None, &false),
            Err(Ok(EscrowError::ContractPaused))
        );
        h.escrow.set_paused(&false);

        // Cancel agreement allows immediate refund before deadline_ledger
        h.escrow.cancel_agreement(&4);
        assert_eq!(h.escrow.refund_contributor(&4, &h.funder), 1_500_000);
    }
}
