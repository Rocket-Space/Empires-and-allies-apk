use serde::{Deserialize, Serialize};
use thiserror::Error;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Resource {
    Coins,
    Oil,
    Wood,
    Aluminum,
    Copper,
    Gold,
    Iron,
    Uranium,
    Energy,
}

pub const ALL_RESOURCES: [Resource; 9] = [
    Resource::Coins,
    Resource::Oil,
    Resource::Wood,
    Resource::Aluminum,
    Resource::Copper,
    Resource::Gold,
    Resource::Iron,
    Resource::Uranium,
    Resource::Energy,
];

impl Resource {
    pub fn from_key(key: &str) -> Option<Self> {
        ALL_RESOURCES.iter().copied().find(|r| format!("{r:?}").to_lowercase() == key)
    }

    pub const fn index(self) -> usize {
        match self {
            Resource::Coins => 0,
            Resource::Oil => 1,
            Resource::Wood => 2,
            Resource::Aluminum => 3,
            Resource::Copper => 4,
            Resource::Gold => 5,
            Resource::Iron => 6,
            Resource::Uranium => 7,
            Resource::Energy => 8,
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct Amount {
    pub resource: Resource,
    pub value: i64,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct Cost(Vec<Amount>);

impl Cost {
    pub fn new(entries: impl IntoIterator<Item = (Resource, i64)>) -> Self {
        Self(entries.into_iter().map(|(resource, value)| Amount { resource, value }).collect())
    }

    pub fn entries(&self) -> &[Amount] {
        &self.0
    }

    pub fn is_empty(&self) -> bool {
        self.0.is_empty()
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Wallet {
    amounts: [i64; 9],
}

impl Default for Wallet {
    fn default() -> Self {
        Self { amounts: [0; 9] }
    }
}

#[derive(Debug, Error, PartialEq, Eq)]
pub enum EconomyError {
    #[error("insufficient {resource:?}: have {have}, need {need}")]
    Insufficient { resource: Resource, have: i64, need: i64 },
    #[error("negative amount for {0:?}")]
    Negative(Resource),
}

impl Wallet {
    pub fn get(&self, resource: Resource) -> i64 {
        self.amounts[resource.index()]
    }

    pub fn set(&mut self, resource: Resource, value: i64) {
        self.amounts[resource.index()] = value;
    }

    pub fn add(&mut self, resource: Resource, value: i64) -> Result<(), EconomyError> {
        if value < 0 {
            return Err(EconomyError::Negative(resource));
        }
        self.amounts[resource.index()] = self.amounts[resource.index()].saturating_add(value);
        Ok(())
    }

    pub fn can_afford(&self, cost: &Cost) -> bool {
        cost.entries().iter().all(|entry| self.get(entry.resource) >= entry.value)
    }

    pub fn spend(&mut self, cost: &Cost) -> Result<(), EconomyError> {
        for entry in cost.entries() {
            let have = self.get(entry.resource);
            if have < entry.value {
                return Err(EconomyError::Insufficient { resource: entry.resource, have, need: entry.value });
            }
        }
        for entry in cost.entries() {
            self.amounts[entry.resource.index()] -= entry.value;
        }
        Ok(())
    }

    pub fn grant(&mut self, cost: &Cost) {
        for entry in cost.entries() {
            self.amounts[entry.resource.index()] = self.amounts[entry.resource.index()].saturating_add(entry.value);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn spend_requires_full_cost() {
        let mut wallet = Wallet::default();
        wallet.add(Resource::Coins, 50).unwrap();
        let cost = Cost::new([(Resource::Coins, 100)]);
        assert!(!wallet.can_afford(&cost));
        assert_eq!(wallet.spend(&cost), Err(EconomyError::Insufficient { resource: Resource::Coins, have: 50, need: 100 }));
        assert_eq!(wallet.get(Resource::Coins), 50);
    }

    #[test]
    fn spend_is_atomic() {
        let mut wallet = Wallet::default();
        wallet.add(Resource::Coins, 100).unwrap();
        wallet.add(Resource::Wood, 5).unwrap();
        let cost = Cost::new([(Resource::Coins, 60), (Resource::Wood, 10)]);
        assert!(wallet.spend(&cost).is_err());
        assert_eq!(wallet.get(Resource::Coins), 100);
        assert_eq!(wallet.get(Resource::Wood), 5);
    }

    #[test]
    fn spend_and_grant() {
        let mut wallet = Wallet::default();
        wallet.add(Resource::Coins, 500).unwrap();
        let cost = Cost::new([(Resource::Coins, 120)]);
        wallet.spend(&cost).unwrap();
        assert_eq!(wallet.get(Resource::Coins), 380);
        wallet.grant(&cost);
        assert_eq!(wallet.get(Resource::Coins), 500);
    }

    #[test]
    fn rejects_negative_income() {
        let mut wallet = Wallet::default();
        assert_eq!(wallet.add(Resource::Oil, -1), Err(EconomyError::Negative(Resource::Oil)));
    }
}
