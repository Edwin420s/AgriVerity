#![no_std]
#![allow(deprecated)]

use soroban_sdk::{
    contract, contracterror, contractimpl, contracttype, symbol_short, Address, BytesN, Env,
    Symbol, Vec,
};

const INSTANCE_BUMP_THRESHOLD: u32 = 17_280; // ~1 day of ledgers
const INSTANCE_BUMP_AMOUNT: u32 = 518_400; // ~30 days
const PERSISTENT_BUMP_THRESHOLD: u32 = 17_280;
const PERSISTENT_BUMP_AMOUNT: u32 = 1_036_800; // ~60 days

#[contracterror]
#[derive(Copy, Clone, Debug, Eq, PartialEq, PartialOrd, Ord)]
#[repr(u32)]
pub enum RegistryError {
    AlreadyInitialized = 1,
    NotInitialized = 2,
    ContractPaused = 3,
    ProjectAlreadyExists = 4,
    ProjectNotFound = 5,
    InvalidStatusTransition = 6,
    InvalidLossBps = 7,
    InvalidBudget = 8,
    PolicyVersionMustIncrease = 9,
    ApproverAlreadyExists = 10,
    ApproverNotFound = 11,
}

#[contracttype]
#[derive(Copy, Clone, Debug, Eq, PartialEq)]
pub enum ProjectStatus {
    Planning = 0,
    Active = 1,
    Paused = 2,
    Completed = 3,
    Cancelled = 4,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ProjectRecord {
    pub project_id: u64,
    pub owner: Address,
    pub funder: Address,
    pub verifier: Address,
    pub commodity_code: Symbol,
    pub country_code: Symbol,
    pub policy_version: u32,
    pub policy_hash: BytesN<32>,
    pub baseline_loss_bps: u32,
    pub target_loss_bps: u32,
    pub budget_stroops: i128,
    pub status: ProjectStatus,
    pub created_ledger: u32,
    pub updated_ledger: u32,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct RegisterProjectParams {
    pub project_id: u64,
    pub owner: Address,
    pub funder: Address,
    pub verifier: Address,
    pub commodity_code: Symbol,
    pub country_code: Symbol,
    pub policy_version: u32,
    pub policy_hash: BytesN<32>,
    pub baseline_loss_bps: u32,
    pub target_loss_bps: u32,
    pub budget_stroops: i128,
}

#[contracttype]
#[derive(Clone)]
pub enum DataKey {
    Admin,
    Paused,
    ProjectCount,
    Project(u64),
    Approvers(u64),
}

fn require_admin(env: &Env) -> Result<Address, RegistryError> {
    let admin: Address = env
        .storage()
        .instance()
        .get(&DataKey::Admin)
        .ok_or(RegistryError::NotInitialized)?;
    admin.require_auth();
    Ok(admin)
}

fn require_not_paused(env: &Env) -> Result<(), RegistryError> {
    let paused: bool = env
        .storage()
        .instance()
        .get(&DataKey::Paused)
        .unwrap_or(false);
    if paused {
        return Err(RegistryError::ContractPaused);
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

/// AgriVerity Project & Policy Registry.
/// Anchors agricultural project identifiers, policy versions, roles, and approver rosters on Stellar.
#[contract]
pub struct ProjectRegistry;

#[contractimpl]
impl ProjectRegistry {
    pub fn initialize(env: Env, admin: Address) -> Result<(), RegistryError> {
        if env.storage().instance().has(&DataKey::Admin) {
            return Err(RegistryError::AlreadyInitialized);
        }
        admin.require_auth();
        env.storage().instance().set(&DataKey::Admin, &admin);
        env.storage().instance().set(&DataKey::Paused, &false);
        env.storage().instance().set(&DataKey::ProjectCount, &0u64);
        bump_instance(&env);
        env.events().publish((symbol_short!("init"),), admin);
        Ok(())
    }

    pub fn set_paused(env: Env, paused: bool) -> Result<(), RegistryError> {
        require_admin(&env)?;
        env.storage().instance().set(&DataKey::Paused, &paused);
        bump_instance(&env);
        env.events().publish((symbol_short!("paused"),), paused);
        Ok(())
    }

    pub fn is_paused(env: Env) -> bool {
        env.storage()
            .instance()
            .get(&DataKey::Paused)
            .unwrap_or(false)
    }

    pub fn register_project(
        env: Env,
        params: RegisterProjectParams,
    ) -> Result<ProjectRecord, RegistryError> {
        require_admin(&env)?;
        require_not_paused(&env)?;

        if params.baseline_loss_bps > 10_000
            || params.target_loss_bps > 10_000
            || params.target_loss_bps > params.baseline_loss_bps
        {
            return Err(RegistryError::InvalidLossBps);
        }
        if params.budget_stroops < 0 {
            return Err(RegistryError::InvalidBudget);
        }

        let key = DataKey::Project(params.project_id);
        if env.storage().persistent().has(&key) {
            return Err(RegistryError::ProjectAlreadyExists);
        }

        let ledger = env.ledger().sequence();
        let record = ProjectRecord {
            project_id: params.project_id,
            owner: params.owner.clone(),
            funder: params.funder.clone(),
            verifier: params.verifier.clone(),
            commodity_code: params.commodity_code,
            country_code: params.country_code,
            policy_version: params.policy_version,
            policy_hash: params.policy_hash,
            baseline_loss_bps: params.baseline_loss_bps,
            target_loss_bps: params.target_loss_bps,
            budget_stroops: params.budget_stroops,
            status: ProjectStatus::Planning,
            created_ledger: ledger,
            updated_ledger: ledger,
        };

        env.storage().persistent().set(&key, &record);
        bump_persistent(&env, &key);

        let mut approvers = Vec::new(&env);
        approvers.push_back(params.funder.clone());
        if params.verifier != params.funder {
            approvers.push_back(params.verifier.clone());
        }
        let approvers_key = DataKey::Approvers(params.project_id);
        env.storage().persistent().set(&approvers_key, &approvers);
        bump_persistent(&env, &approvers_key);

        let count: u64 = env
            .storage()
            .instance()
            .get(&DataKey::ProjectCount)
            .unwrap_or(0);
        env.storage()
            .instance()
            .set(&DataKey::ProjectCount, &(count + 1));
        bump_instance(&env);

        env.events().publish(
            (symbol_short!("proj_reg"), params.project_id),
            (params.owner, params.funder, params.verifier),
        );

        Ok(record)
    }

    pub fn update_status(
        env: Env,
        project_id: u64,
        new_status: ProjectStatus,
    ) -> Result<ProjectRecord, RegistryError> {
        require_admin(&env)?;
        require_not_paused(&env)?;

        let key = DataKey::Project(project_id);
        let mut record: ProjectRecord = env
            .storage()
            .persistent()
            .get(&key)
            .ok_or(RegistryError::ProjectNotFound)?;

        // Terminal states cannot be reopened
        if matches!(record.status, ProjectStatus::Completed | ProjectStatus::Cancelled) {
            return Err(RegistryError::InvalidStatusTransition);
        }
        if record.status == new_status {
            return Err(RegistryError::InvalidStatusTransition);
        }

        record.status = new_status;
        record.updated_ledger = env.ledger().sequence();
        env.storage().persistent().set(&key, &record);
        bump_persistent(&env, &key);
        bump_instance(&env);

        env.events()
            .publish((symbol_short!("proj_st"), project_id), new_status);

        Ok(record)
    }

    pub fn update_policy(
        env: Env,
        project_id: u64,
        policy_version: u32,
        policy_hash: BytesN<32>,
    ) -> Result<ProjectRecord, RegistryError> {
        require_admin(&env)?;
        require_not_paused(&env)?;

        let key = DataKey::Project(project_id);
        let mut record: ProjectRecord = env
            .storage()
            .persistent()
            .get(&key)
            .ok_or(RegistryError::ProjectNotFound)?;

        if policy_version <= record.policy_version {
            return Err(RegistryError::PolicyVersionMustIncrease);
        }

        record.policy_version = policy_version;
        record.policy_hash = policy_hash.clone();
        record.updated_ledger = env.ledger().sequence();
        env.storage().persistent().set(&key, &record);
        bump_persistent(&env, &key);
        bump_instance(&env);

        env.events()
            .publish((symbol_short!("pol_upd"), project_id), (policy_version, policy_hash));

        Ok(record)
    }

    pub fn add_approver(env: Env, project_id: u64, approver: Address) -> Result<(), RegistryError> {
        require_admin(&env)?;
        require_not_paused(&env)?;

        let proj_key = DataKey::Project(project_id);
        if !env.storage().persistent().has(&proj_key) {
            return Err(RegistryError::ProjectNotFound);
        }

        let key = DataKey::Approvers(project_id);
        let mut approvers: Vec<Address> = env
            .storage()
            .persistent()
            .get(&key)
            .unwrap_or_else(|| Vec::new(&env));

        if approvers.contains(&approver) {
            return Err(RegistryError::ApproverAlreadyExists);
        }
        approvers.push_back(approver.clone());
        env.storage().persistent().set(&key, &approvers);
        bump_persistent(&env, &key);
        bump_instance(&env);

        env.events()
            .publish((symbol_short!("appr_add"), project_id), approver);
        Ok(())
    }

    pub fn remove_approver(
        env: Env,
        project_id: u64,
        approver: Address,
    ) -> Result<(), RegistryError> {
        require_admin(&env)?;
        require_not_paused(&env)?;

        let key = DataKey::Approvers(project_id);
        let approvers: Vec<Address> = env
            .storage()
            .persistent()
            .get(&key)
            .ok_or(RegistryError::ProjectNotFound)?;

        let mut next = Vec::new(&env);
        let mut found = false;
        for a in approvers.iter() {
            if a == approver {
                found = true;
            } else {
                next.push_back(a);
            }
        }
        if !found {
            return Err(RegistryError::ApproverNotFound);
        }

        env.storage().persistent().set(&key, &next);
        bump_persistent(&env, &key);
        bump_instance(&env);

        env.events()
            .publish((symbol_short!("appr_rem"), project_id), approver);
        Ok(())
    }

    pub fn is_approver(env: Env, project_id: u64, candidate: Address) -> bool {
        let key = DataKey::Approvers(project_id);
        let approvers: Vec<Address> = env
            .storage()
            .persistent()
            .get(&key)
            .unwrap_or_else(|| Vec::new(&env));
        approvers.contains(&candidate)
    }

    pub fn get_approvers(env: Env, project_id: u64) -> Vec<Address> {
        env.storage()
            .persistent()
            .get(&DataKey::Approvers(project_id))
            .unwrap_or_else(|| Vec::new(&env))
    }

    pub fn get_project(env: Env, project_id: u64) -> Result<ProjectRecord, RegistryError> {
        env.storage()
            .persistent()
            .get(&DataKey::Project(project_id))
            .ok_or(RegistryError::ProjectNotFound)
    }

    pub fn project_count(env: Env) -> u64 {
        env.storage()
            .instance()
            .get(&DataKey::ProjectCount)
            .unwrap_or(0)
    }
}

#[cfg(test)]
mod test {
    use super::*;
    use soroban_sdk::testutils::Address as _;

    fn setup() -> (Env, ProjectRegistryClient<'static>, Address) {
        let env = Env::default();
        env.mock_all_auths();
        let contract_id = env.register(ProjectRegistry, ());
        let client = ProjectRegistryClient::new(&env, &contract_id);
        let admin = Address::generate(&env);
        client.initialize(&admin);
        (env, client, admin)
    }

    #[test]
    fn register_update_and_approvers_lifecycle() {
        let (env, client, _) = setup();
        let owner = Address::generate(&env);
        let funder = Address::generate(&env);
        let verifier = Address::generate(&env);
        let policy_hash = BytesN::from_array(&env, &[7u8; 32]);

        let rec = client.register_project(&RegisterProjectParams {
            project_id: 1,
            owner: owner.clone(),
            funder: funder.clone(),
            verifier: verifier.clone(),
            commodity_code: symbol_short!("MAIZE"),
            country_code: symbol_short!("KEN"),
            policy_version: 1,
            policy_hash,
            baseline_loss_bps: 1850,
            target_loss_bps: 750,
            budget_stroops: 50_000_0000000,
        });
        assert_eq!(rec.project_id, 1);
        assert_eq!(rec.status, ProjectStatus::Planning);
        assert_eq!(client.project_count(), 1);
        assert!(client.is_approver(&1, &funder));
        assert!(client.is_approver(&1, &verifier));

        let active = client.update_status(&1, &ProjectStatus::Active);
        assert_eq!(active.status, ProjectStatus::Active);

        let new_hash = BytesN::from_array(&env, &[9u8; 32]);
        let updated = client.update_policy(&1, &2, &new_hash);
        assert_eq!(updated.policy_version, 2);
        assert_eq!(updated.policy_hash, new_hash);

        let extra_approver = Address::generate(&env);
        client.add_approver(&1, &extra_approver);
        assert!(client.is_approver(&1, &extra_approver));
        client.remove_approver(&1, &extra_approver);
        assert!(!client.is_approver(&1, &extra_approver));
    }

    #[test]
    fn rejects_invalid_loss_bps_and_terminal_reopen() {
        let (env, client, _) = setup();
        let owner = Address::generate(&env);
        let funder = Address::generate(&env);
        let verifier = Address::generate(&env);
        let policy_hash = BytesN::from_array(&env, &[1u8; 32]);

        // target > baseline should fail
        let bad = client.try_register_project(&RegisterProjectParams {
            project_id: 1,
            owner: owner.clone(),
            funder: funder.clone(),
            verifier: verifier.clone(),
            commodity_code: symbol_short!("POTATO"),
            country_code: symbol_short!("KEN"),
            policy_version: 1,
            policy_hash: policy_hash.clone(),
            baseline_loss_bps: 1000,
            target_loss_bps: 1500,
            budget_stroops: 1000,
        });
        assert_eq!(bad, Err(Ok(RegistryError::InvalidLossBps)));

        client.register_project(&RegisterProjectParams {
            project_id: 2,
            owner,
            funder,
            verifier,
            commodity_code: symbol_short!("POTATO"),
            country_code: symbol_short!("KEN"),
            policy_version: 1,
            policy_hash,
            baseline_loss_bps: 2000,
            target_loss_bps: 900,
            budget_stroops: 1000,
        });
        client.update_status(&2, &ProjectStatus::Completed);
        let reopen = client.try_update_status(&2, &ProjectStatus::Active);
        assert_eq!(reopen, Err(Ok(RegistryError::InvalidStatusTransition)));
    }

    #[test]
    fn pause_blocks_mutations() {
        let (env, client, _) = setup();
        client.set_paused(&true);
        assert!(client.is_paused());

        let owner = Address::generate(&env);
        let funder = Address::generate(&env);
        let verifier = Address::generate(&env);
        let policy_hash = BytesN::from_array(&env, &[2u8; 32]);

        let res = client.try_register_project(&RegisterProjectParams {
            project_id: 99,
            owner,
            funder,
            verifier,
            commodity_code: symbol_short!("TOMATO"),
            country_code: symbol_short!("GHA"),
            policy_version: 1,
            policy_hash,
            baseline_loss_bps: 2500,
            target_loss_bps: 1200,
            budget_stroops: 500,
        });
        assert_eq!(res, Err(Ok(RegistryError::ContractPaused)));
    }
}
