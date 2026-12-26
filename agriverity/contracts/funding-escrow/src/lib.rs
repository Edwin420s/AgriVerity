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

}
