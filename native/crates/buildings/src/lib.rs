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
    #[serde(default)]
    pub capacity: i64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Trainable {
    pub unit_id: String,
    #[serde(default)]
    pub cost: Cost,
    #[serde(default)]
    pub train_ms: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct UpgradeLevel {
    pub level: u32,
    #[serde(default)]
    pub cost: Cost,
    #[serde(default)]
    pub upgrade_ms: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct BuildingDef {
    pub id: String,
    pub name: String,
    pub width: u32,
    pub height: u32,
    #[serde(default)]
    pub code: String,
    #[serde(default)]
    pub cost: Cost,
    #[serde(default)]
    pub build_ms: u64,
    #[serde(default)]
    pub production: Option<Production>,
    #[serde(default)]
    pub trains: Vec<Trainable>,
    #[serde(default)]
    pub upgrades: Vec<UpgradeLevel>,
    #[serde(default)]
    pub repair_cost: Cost,
    #[serde(default)]
    pub repair_ms: u64,
    #[serde(default)]
    pub non_removable: bool,
    #[serde(default)]
    pub clear_steps: u32,
    #[serde(default)]
    pub build_steps: u32,
    #[serde(default)]
    pub final_steps: u32,
    #[serde(default)]
    pub produces_wood: i64,
    #[serde(default)]
    pub produces_oil: i64,
    #[serde(default)]
    pub produces_food: i64,
    #[serde(default)]
    pub produces_rare: i64,
    #[serde(default)]
    pub produces_xp: i64,
    #[serde(default)]
    pub store_type: String,
    #[serde(default)]
    pub subtype: String,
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
    ReadyToCollect,
    Training,
    Damaged,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct TrainingJob {
    pub unit_id: String,
    pub started_at_ms: u64,
    pub finish_at_ms: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Building {
    pub uid: u64,
    pub def_id: String,
    pub origin: Pos,
    pub state: BuildingState,
    pub ready_at_ms: u64,
    pub last_yield_ms: u64,
    #[serde(default)]
    pub pending: i64,
    #[serde(default = "default_level")]
    pub level: u32,
    #[serde(default)]
    pub training: Option<TrainingJob>,
    #[serde(default)]
    pub build_phase: u8,
    #[serde(default)]
    pub build_steps_left: u32,
}

fn steps_or_one(value: u32) -> u32 {
    if value == 0 { 1 } else { value }
}

fn default_level() -> u32 {
    1
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct AdvanceReport {
    pub construction_complete: Vec<u64>,
    pub production_ready: Vec<u64>,
    pub training_complete: Vec<u64>,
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
    #[error("building {0} has no finished training")]
    NoTraining(u64),
    #[error("building {0} is already training")]
    AlreadyTraining(u64),
    #[error("unit {0} is not trainable here")]
    UnknownUnit(String),
    #[error("building {0} has no upgrade data for level {1}")]
    NoUpgradeData(u64, u32),
    #[error("building {0} is not damaged")]
    NotDamaged(u64),
    #[error("building {0} is not removable")]
    NotRemovable(u64),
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
        let (build_phase, build_steps_left) = if def.clear_steps == 0 && def.build_steps == 0 && def.final_steps == 0 {
            (3, 0)
        } else {
            (0, steps_or_one(def.clear_steps))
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
                pending: 0,
                level: 1,
                training: None,
                build_phase,
                build_steps_left,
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
                pending: 0,
                level: 1,
                training: None,
                build_phase: 3,
                build_steps_left: 0,
            },
        );
        Some(uid)
    }

    pub fn advance(&mut self, now_ms: u64, catalog: &Catalog) -> AdvanceReport {
        let mut report = AdvanceReport::default();
        for building in self.items.values_mut() {
            if building.state == BuildingState::Constructing && building.build_phase < 3 && building.build_steps_left == 0 {
                building.build_phase = 3;
            }
            match building.state {
                BuildingState::Constructing if building.build_phase >= 3 && now_ms >= building.ready_at_ms => {
                    let producing = catalog.get(&building.def_id).map(|def| def.production.is_some()).unwrap_or(false);
                    building.state = if producing { BuildingState::Producing } else { BuildingState::Idle };
                    building.last_yield_ms = building.ready_at_ms;
                    report.construction_complete.push(building.uid);
                }
                BuildingState::Producing => {
                    let Some(production) = catalog.get(&building.def_id).and_then(|def| def.production.as_ref()) else {
                        building.state = BuildingState::Idle;
                        continue;
                    };
                    if production.interval_ms == 0 || now_ms < building.last_yield_ms + production.interval_ms {
                        continue;
                    }
                    let cycles = (now_ms - building.last_yield_ms) / production.interval_ms;
                    let before = building.pending;
                    building.pending = building.pending.saturating_add(production.amount.saturating_mul(cycles as i64));
                    if production.capacity > 0 {
                        building.pending = building.pending.min(production.capacity);
                    }
                    building.last_yield_ms += cycles * production.interval_ms;
                    if before == 0 && building.pending > 0 {
                        report.production_ready.push(building.uid);
                    }
                }
                BuildingState::Training if now_ms >= building.ready_at_ms => {
                    building.state = BuildingState::ReadyToCollect;
                    report.training_complete.push(building.uid);
                }
                _ => {}
            }
        }
        report
    }

    pub fn collect(&mut self, uid: u64, catalog: &Catalog, wallet: &mut Wallet) -> Result<(Resource, i64), BuildError> {
        let building = self.items.get_mut(&uid).ok_or(BuildError::UnknownUid(uid))?;
        let def = catalog.get(&building.def_id).ok_or_else(|| BuildError::Unknown(building.def_id.clone()))?;
        let production = def.production.as_ref().ok_or(BuildError::NotProducing(uid))?;
        if building.pending <= 0 {
            return Err(BuildError::NotProducing(uid));
        }
        let amount = building.pending;
        building.pending = 0;
        wallet
            .add(production.resource, amount)
            .map_err(|_| BuildError::Economy(EconomyError::Negative(production.resource)))?;
        Ok((production.resource, amount))
    }

    pub fn advance_step(&mut self, uid: u64, catalog: &Catalog) -> Result<(), BuildError> {
        let building = self.items.get_mut(&uid).ok_or(BuildError::UnknownUid(uid))?;
        if building.state != BuildingState::Constructing || building.build_phase >= 3 {
            return Err(BuildError::NotProducing(uid));
        }
        let def = catalog.get(&building.def_id).ok_or_else(|| BuildError::Unknown(building.def_id.clone()))?;
        building.build_steps_left = building.build_steps_left.saturating_sub(1);
        if building.build_steps_left == 0 {
            building.build_phase += 1;
            building.build_steps_left = match building.build_phase {
                1 => steps_or_one(def.build_steps),
                2 => steps_or_one(def.final_steps),
                _ => 0,
            };
        }
        Ok(())
    }

    pub fn train(&mut self, uid: u64, unit_id: &str, now_ms: u64, catalog: &Catalog, wallet: &mut Wallet) -> Result<TrainingJob, BuildError> {
        let building = self.items.get_mut(&uid).ok_or(BuildError::UnknownUid(uid))?;
        if building.training.is_some() || building.state == BuildingState::Training {
            return Err(BuildError::AlreadyTraining(uid));
        }
        if building.state == BuildingState::Constructing {
            return Err(BuildError::NotProducing(uid));
        }
        let def = catalog.get(&building.def_id).ok_or_else(|| BuildError::Unknown(building.def_id.clone()))?;
        let trainable = def
            .trains
            .iter()
            .find(|entry| entry.unit_id == unit_id)
            .ok_or_else(|| BuildError::UnknownUnit(unit_id.to_string()))?;
        wallet.spend(&trainable.cost)?;
        let job = TrainingJob {
            unit_id: unit_id.to_string(),
            started_at_ms: now_ms,
            finish_at_ms: now_ms + trainable.train_ms,
        };
        building.training = Some(job.clone());
        building.state = BuildingState::Training;
        building.ready_at_ms = job.finish_at_ms;
        Ok(job)
    }

    pub fn collect_training(&mut self, uid: u64, now_ms: u64, catalog: &Catalog) -> Result<String, BuildError> {
        let building = self.items.get_mut(&uid).ok_or(BuildError::UnknownUid(uid))?;
        let Some(job) = building.training.clone() else {
            return Err(BuildError::NoTraining(uid));
        };
        if now_ms < job.finish_at_ms {
            return Err(BuildError::NoTraining(uid));
        }
        building.training = None;
        let producing = catalog.get(&building.def_id).map(|def| def.production.is_some()).unwrap_or(false);
        building.state = if producing { BuildingState::Producing } else { BuildingState::Idle };
        building.last_yield_ms = now_ms;
        Ok(job.unit_id)
    }

    pub fn upgrade(&mut self, uid: u64, now_ms: u64, catalog: &Catalog, wallet: &mut Wallet) -> Result<u32, BuildError> {
        let building = self.items.get_mut(&uid).ok_or(BuildError::UnknownUid(uid))?;
        if matches!(building.state, BuildingState::Constructing | BuildingState::Training) {
            return Err(BuildError::NotProducing(uid));
        }
        let def = catalog.get(&building.def_id).ok_or_else(|| BuildError::Unknown(building.def_id.clone()))?;
        let next_level = building.level + 1;
        let upgrade = def
            .upgrades
            .iter()
            .find(|entry| entry.level == next_level)
            .ok_or(BuildError::NoUpgradeData(uid, next_level))?;
        wallet.spend(&upgrade.cost)?;
        building.level = next_level;
        building.state = BuildingState::Constructing;
        building.ready_at_ms = now_ms + upgrade.upgrade_ms;
        building.pending = 0;
        Ok(next_level)
    }

    pub fn mark_damaged(&mut self, uid: u64) -> bool {
        if let Some(building) = self.items.get_mut(&uid) {
            building.state = BuildingState::Damaged;
            building.pending = 0;
            building.training = None;
            true
        } else {
            false
        }
    }

    pub fn repair(&mut self, uid: u64, now_ms: u64, catalog: &Catalog, wallet: &mut Wallet) -> Result<u64, BuildError> {
        let building = self.items.get_mut(&uid).ok_or(BuildError::UnknownUid(uid))?;
        if building.state != BuildingState::Damaged {
            return Err(BuildError::NotDamaged(uid));
        }
        let def = catalog.get(&building.def_id).ok_or_else(|| BuildError::Unknown(building.def_id.clone()))?;
        wallet.spend(&def.repair_cost)?;
        building.state = BuildingState::Constructing;
        building.ready_at_ms = now_ms + def.repair_ms.max(1);
        building.last_yield_ms = building.ready_at_ms;
        building.pending = 0;
        Ok(building.ready_at_ms)
    }

    pub fn remove(&mut self, uid: u64, grid: &mut Grid, catalog: &Catalog) -> Result<Building, BuildError> {
        let building = self.items.get(&uid).cloned().ok_or(BuildError::UnknownUid(uid))?;
        let def = catalog.get(&building.def_id).ok_or_else(|| BuildError::Unknown(building.def_id.clone()))?;
        let clearable = building.state == BuildingState::Damaged
            || def.store_type.is_empty()
            || (def.store_type == "Buildable" && def.subtype == "prop");
        if !clearable || (def.non_removable && building.state != BuildingState::Damaged) {
            return Err(BuildError::NotRemovable(uid));
        }
        grid.release(building.origin, (def.width, def.height));
        self.items.remove(&uid);
        Ok(building)
    }

    pub fn relocate(&mut self, uid: u64, origin: Pos, grid: &mut Grid, catalog: &Catalog) -> Result<(), BuildError> {
        let building = self.items.get(&uid).cloned().ok_or(BuildError::UnknownUid(uid))?;
        let def = catalog.get(&building.def_id).ok_or_else(|| BuildError::Unknown(building.def_id.clone()))?;
        grid.release(building.origin, (def.width, def.height));
        if !grid.occupy(origin, (def.width, def.height)) {
            grid.occupy(building.origin, (def.width, def.height));
            return Err(BuildError::Space);
        }
        if let Some(building) = self.items.get_mut(&uid) {
            building.origin = origin;
        }
        Ok(())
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
            ..Default::default()
        });
        catalog.insert(BuildingDef {
            id: "farm".into(),
            name: "Farm".into(),
            width: 2,
            height: 2,
            cost: Cost::new([(Resource::Wood, 5)]),
            build_ms: 0,
            production: Some(Production { resource: Resource::Coins, amount: 5, interval_ms: 1000, capacity: 20 }),
            ..Default::default()
        });
        catalog.insert(BuildingDef {
            id: "barracks".into(),
            name: "Barracks".into(),
            width: 2,
            height: 2,
            cost: Cost::new([(Resource::Wood, 5)]),
            build_ms: 1000,
            trains: vec![Trainable { unit_id: "infantry".into(), cost: Cost::new([(Resource::Coins, 10)]), train_ms: 500 }],
            ..Default::default()
        });
        catalog
    }

    fn wallet(wood: i64, coins: i64) -> Wallet {
        let mut wallet = Wallet::default();
        wallet.add(Resource::Wood, wood).unwrap();
        wallet.add(Resource::Coins, coins).unwrap();
        wallet
    }

    #[test]
    fn place_pays_and_occupies() {
        let catalog = catalog();
        let mut grid = Grid::new(Bounds::new(8, 8));
        let mut wallet = wallet(20, 0);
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
    fn production_accumulates_and_collects_once() {
        let catalog = catalog();
        let mut grid = Grid::new(Bounds::new(8, 8));
        let mut wallet = wallet(5, 0);
        let mut buildings = Buildings::default();
        let uid = buildings.place(catalog.get("farm").unwrap(), Pos::new(0, 0), &mut grid, &mut wallet, 0).unwrap();
        let report = buildings.advance(2500, &catalog);
        assert_eq!(report.production_ready, vec![uid]);
        let (resource, amount) = buildings.collect(uid, &catalog, &mut wallet).unwrap();
        assert_eq!(resource, Resource::Coins);
        assert_eq!(amount, 10);
        assert_eq!(wallet.get(Resource::Coins), 10);
        assert!(buildings.collect(uid, &catalog, &mut wallet).is_err());
    }

    #[test]
    fn production_respects_capacity() {
        let catalog = catalog();
        let mut grid = Grid::new(Bounds::new(8, 8));
        let mut wallet = wallet(5, 0);
        let mut buildings = Buildings::default();
        let uid = buildings.place(catalog.get("farm").unwrap(), Pos::new(0, 0), &mut grid, &mut wallet, 0).unwrap();
        buildings.advance(10_000, &catalog);
        let (_, amount) = buildings.collect(uid, &catalog, &mut wallet).unwrap();
        assert_eq!(amount, 20);
    }

    #[test]
    fn construction_must_finish_before_training() {
        let catalog = catalog();
        let mut grid = Grid::new(Bounds::new(8, 8));
        let mut wallet = wallet(5, 100);
        let mut buildings = Buildings::default();
        let uid = buildings.place(catalog.get("barracks").unwrap(), Pos::new(0, 0), &mut grid, &mut wallet, 0).unwrap();
        assert!(buildings.train(uid, "infantry", 0, &catalog, &mut wallet).is_err());
        let report = buildings.advance(1000, &catalog);
        assert_eq!(report.construction_complete, vec![uid]);
        let job = buildings.train(uid, "infantry", 1000, &catalog, &mut wallet).unwrap();
        assert_eq!(job.finish_at_ms, 1500);
        assert_eq!(wallet.get(Resource::Coins), 90);
        assert!(buildings.collect_training(uid, 1200, &catalog).is_err());
        let report = buildings.advance(1600, &catalog);
        assert_eq!(report.training_complete, vec![uid]);
        assert_eq!(buildings.collect_training(uid, 1600, &catalog).unwrap(), "infantry");
    }

    #[test]
    fn upgrade_requires_data_and_time() {
        let mut catalog = catalog();
        let mut hut = catalog.get("hut").unwrap().clone();
        hut.upgrades = vec![UpgradeLevel { level: 2, cost: Cost::new([(Resource::Wood, 5)]), upgrade_ms: 1000 }];
        catalog.insert(hut);
        let mut grid = Grid::new(Bounds::new(8, 8));
        let mut wallet = wallet(20, 0);
        let mut buildings = Buildings::default();
        let uid = buildings.place(catalog.get("hut").unwrap(), Pos::new(0, 0), &mut grid, &mut wallet, 0).unwrap();
        assert_eq!(buildings.upgrade(uid, 0, &catalog, &mut wallet).unwrap(), 2);
        assert_eq!(wallet.get(Resource::Wood), 5);
        let report = buildings.advance(1000, &catalog);
        assert_eq!(report.construction_complete, vec![uid]);
        assert!(buildings.upgrade(uid, 1000, &catalog, &mut wallet).is_err());
    }

    #[test]
    fn remove_releases_grid_space() {
        let catalog = catalog();
        let mut grid = Grid::new(Bounds::new(8, 8));
        let mut wallet = wallet(20, 0);
        let mut buildings = Buildings::default();
        let uid = buildings.place(catalog.get("hut").unwrap(), Pos::new(1, 1), &mut grid, &mut wallet, 0).unwrap();
        assert_eq!(grid.occupied_len(), 4);
        buildings.remove(uid, &mut grid, &catalog).unwrap();
        assert_eq!(grid.occupied_len(), 0);
        assert!(buildings.get(uid).is_none());
    }

    #[test]
    fn damaged_building_repairs() {
        let catalog = catalog();
        let mut grid = Grid::new(Bounds::new(8, 8));
        let mut wallet = wallet(20, 0);
        let mut buildings = Buildings::default();
        let uid = buildings.place(catalog.get("hut").unwrap(), Pos::new(1, 1), &mut grid, &mut wallet, 0).unwrap();
        assert!(buildings.mark_damaged(uid));
        assert_eq!(buildings.get(uid).unwrap().state, BuildingState::Damaged);
        buildings.repair(uid, 10, &catalog, &mut wallet).unwrap();
        assert_eq!(buildings.get(uid).unwrap().state, BuildingState::Constructing);
        let report = buildings.advance(11, &catalog);
        assert_eq!(report.construction_complete, vec![uid]);
    }
}
