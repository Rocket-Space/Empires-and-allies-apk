use empires_economy::{Cost, EconomyError, Resource, Wallet};
use empires_world::{Grid, Pos};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use thiserror::Error;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Production {
    pub resource: Resource,
    pub amount: i64,
    pub interval_ms: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct BuildingDef {
    pub id: String,
    pub name: String,
    pub width: u32,
    pub height: u32,
    #[serde(default)]
    pub cost: Cost,
    #[serde(default)]
    pub build_ms: u64,
    #[serde(default)]
    pub production: Option<Production>,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct Catalog(BTreeMap<String, BuildingDef>);

impl Catalog {
    pub fn from_json(raw: &str) -> Result<Self, serde_json::Error> {
        let defs: Vec<BuildingDef> = serde_json::from_str(raw)?;
        Ok(Self(defs.into_iter().map(|def| (def.id.clone(), def)).collect()))
    }

    pub fn get(&self, id: &str) -> Option<&BuildingDef> {
        self.0.get(id)
    }

    pub fn insert(&mut self, def: BuildingDef) {
        self.0.insert(def.id.clone(), def);
    }

    pub fn len(&self) -> usize {
        self.0.len()
    }

    pub fn is_empty(&self) -> bool {
        self.0.is_empty()
    }

    pub fn iter(&self) -> impl Iterator<Item = &BuildingDef> {
        self.0.values()
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum BuildingState {
    Constructing,
    Idle,
    Producing,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Building {
    pub uid: u64,
    pub def_id: String,
    pub origin: Pos,
    pub state: BuildingState,
    pub ready_at_ms: u64,
    pub last_yield_ms: u64,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct Buildings {
    items: BTreeMap<u64, Building>,
    next_uid: u64,
}

#[derive(Debug, Error)]
pub enum BuildError {
    #[error("space is not available")]
    Space,
    #[error(transparent)]
    Economy(#[from] EconomyError),
    #[error("unknown building {0}")]
    Unknown(String),
    #[error("unknown building uid {0}")]
    UnknownUid(u64),
    #[error("building {0} is not producing")]
    NotProducing(u64),
}

impl Buildings {
    pub fn place(&mut self, def: &BuildingDef, origin: Pos, grid: &mut Grid, wallet: &mut Wallet, now_ms: u64) -> Result<u64, BuildError> {
        if !grid.can_place(origin, (def.width, def.height)) {
            return Err(BuildError::Space);
        }
        wallet.spend(&def.cost)?;
        grid.occupy(origin, (def.width, def.height));
        let uid = self.next_uid;
        self.next_uid += 1;
        let state = if def.build_ms > 0 {
            BuildingState::Constructing
        } else if def.production.is_some() {
            BuildingState::Producing
        } else {
            BuildingState::Idle
        };
        self.items.insert(
            uid,
            Building {
                uid,
                def_id: def.id.clone(),
                origin,
                state,
                ready_at_ms: now_ms + def.build_ms,
                last_yield_ms: now_ms + def.build_ms,
            },
        );
        Ok(uid)
    }

    pub fn insert_existing(&mut self, def: &BuildingDef, origin: Pos, grid: &mut Grid) -> Option<u64> {
        if !grid.occupy(origin, (def.width, def.height)) {
            return None;
        }
        let uid = self.next_uid;
        self.next_uid += 1;
        self.items.insert(
            uid,
            Building {
                uid,
                def_id: def.id.clone(),
                origin,
                state: if def.production.is_some() { BuildingState::Producing } else { BuildingState::Idle },
                ready_at_ms: 0,
                last_yield_ms: 0,
            },
        );
        Some(uid)
    }

    pub fn advance(&mut self, now_ms: u64, catalog: &Catalog) -> Vec<u64> {
        let mut ready = Vec::new();
        for building in self.items.values_mut() {
            if building.state == BuildingState::Constructing && now_ms >= building.ready_at_ms {
                let producing = catalog
                    .get(&building.def_id)
                    .map(|def| def.production.is_some())
                    .unwrap_or(false);
                building.state = if producing { BuildingState::Producing } else { BuildingState::Idle };
                building.last_yield_ms = now_ms;
                ready.push(building.uid);
            }
        }
        ready
    }

    pub fn collect(&mut self, uid: u64, now_ms: u64, catalog: &Catalog, wallet: &mut Wallet) -> Result<(Resource, i64), BuildError> {
        let building = self.items.get_mut(&uid).ok_or(BuildError::UnknownUid(uid))?;
        let def = catalog.get(&building.def_id).ok_or_else(|| BuildError::Unknown(building.def_id.clone()))?;
        let production = def.production.as_ref().ok_or(BuildError::NotProducing(uid))?;
        if building.state != BuildingState::Producing || now_ms < building.last_yield_ms + production.interval_ms {
            return Err(BuildError::NotProducing(uid));
        }
        let cycles = (now_ms - building.last_yield_ms) / production.interval_ms;
        let amount = production.amount * cycles as i64;
        building.last_yield_ms += cycles * production.interval_ms;
        wallet
            .add(production.resource, amount)
            .map_err(|_| BuildError::Economy(EconomyError::Negative(production.resource)))?;
        Ok((production.resource, amount))
    }

    pub fn get(&self, uid: u64) -> Option<&Building> {
        self.items.get(&uid)
    }

    pub fn len(&self) -> usize {
        self.items.len()
    }

    pub fn is_empty(&self) -> bool {
        self.items.is_empty()
    }

    pub fn iter(&self) -> impl Iterator<Item = &Building> {
        self.items.values()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use empires_world::Bounds;

    fn catalog() -> Catalog {
        let mut catalog = Catalog::default();
        catalog.insert(BuildingDef {
            id: "hut".into(),
            name: "Small Island Hut".into(),
            width: 2,
            height: 2,
            cost: Cost::new([(Resource::Wood, 10)]),
            build_ms: 0,
            production: None,
        });
        catalog.insert(BuildingDef {
            id: "farm".into(),
            name: "Farm".into(),
            width: 2,
            height: 2,
            cost: Cost::new([(Resource::Wood, 5)]),
            build_ms: 0,
            production: Some(Production { resource: Resource::Coins, amount: 5, interval_ms: 1000 }),
        });
        catalog
    }

    #[test]
    fn place_pays_and_occupies() {
        let catalog = catalog();
        let mut grid = Grid::new(Bounds::new(8, 8));
        let mut wallet = Wallet::default();
        wallet.add(Resource::Wood, 20).unwrap();
        let mut buildings = Buildings::default();
        let uid = buildings.place(catalog.get("hut").unwrap(), Pos::new(1, 1), &mut grid, &mut wallet, 0).unwrap();
        assert_eq!(wallet.get(Resource::Wood), 10);
        assert_eq!(grid.occupied_len(), 4);
        assert!(buildings.get(uid).is_some());
        assert!(buildings.place(catalog.get("hut").unwrap(), Pos::new(2, 2), &mut grid, &mut wallet, 0).is_err());
    }

    #[test]
    fn place_rejects_when_poor() {
        let catalog = catalog();
        let mut grid = Grid::new(Bounds::new(8, 8));
        let mut wallet = Wallet::default();
        let mut buildings = Buildings::default();
        assert!(buildings.place(catalog.get("hut").unwrap(), Pos::new(1, 1), &mut grid, &mut wallet, 0).is_err());
        assert_eq!(grid.occupied_len(), 0);
    }

    #[test]
    fn production_accumulates_by_cycles() {
        let catalog = catalog();
        let mut grid = Grid::new(Bounds::new(8, 8));
        let mut wallet = Wallet::default();
        wallet.add(Resource::Wood, 5).unwrap();
        let mut buildings = Buildings::default();
        let uid = buildings.place(catalog.get("farm").unwrap(), Pos::new(0, 0), &mut grid, &mut wallet, 0).unwrap();
        let (resource, amount) = buildings.collect(uid, 2500, &catalog, &mut wallet).unwrap();
        assert_eq!(resource, Resource::Coins);
        assert_eq!(amount, 10);
        assert_eq!(wallet.get(Resource::Coins), 10);
    }
}
