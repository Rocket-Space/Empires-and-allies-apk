use empires_buildings::{BuildError, BuildingState, Buildings, Catalog};
use empires_economy::{Resource, Wallet, ALL_RESOURCES};
use empires_save::{SaveError, SaveStore, SCHEMA_VERSION};
use empires_world::{Bounds, Grid, Pos};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use thiserror::Error;

#[derive(Debug, Error)]
pub enum SimError {
    #[error(transparent)]
    Build(#[from] BuildError),
    #[error(transparent)]
    Save(#[from] SaveError),
    #[error("json error: {0}")]
    Json(#[from] serde_json::Error),
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
pub enum Command {
    PlaceBuilding { def_id: String, x: i32, y: i32 },
    Advance { ms: u64 },
    Collect { uid: u64 },
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
pub enum Event {
    BuildingPlaced { uid: u64, def_id: String, x: i32, y: i32 },
    ResourcesChanged { wallet: BTreeMap<String, i64> },
    Collected { uid: u64, resource: Resource, amount: i64 },
    ProductionReady { uid: u64 },
    Rejected { reason: String },
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ObjectSnapshot {
    pub uid: u64,
    pub def_id: String,
    pub name: String,
    pub x: i32,
    pub y: i32,
    pub width: u32,
    pub height: u32,
    pub state: BuildingState,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Snapshot {
    pub clock_ms: u64,
    pub wallet: BTreeMap<String, i64>,
    pub objects: Vec<ObjectSnapshot>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Engine {
    pub catalog: Catalog,
    pub grid: Grid,
    pub wallet: Wallet,
    pub buildings: Buildings,
    pub clock_ms: u64,
}

#[derive(Debug, Deserialize)]
struct Island {
    #[serde(default)]
    objects: Vec<IslandObject>,
}

#[derive(Debug, Deserialize)]
struct IslandObject {
    #[serde(rename = "itemName")]
    item_name: String,
    position: String,
}

fn wallet_map(wallet: &Wallet) -> BTreeMap<String, i64> {
    ALL_RESOURCES.iter().map(|r| (format!("{r:?}").to_lowercase(), wallet.get(*r))).collect()
}

impl Engine {
    pub fn new(catalog: Catalog, bounds: Bounds) -> Self {
        Self { catalog, grid: Grid::new(bounds), wallet: Wallet::default(), buildings: Buildings::default(), clock_ms: 0 }
    }

    pub fn apply(&mut self, command: Command) -> Vec<Event> {
        match command {
            Command::PlaceBuilding { def_id, x, y } => {
                let Some(def) = self.catalog.get(&def_id).cloned() else {
                    return vec![Event::Rejected { reason: format!("unknown building {def_id}") }];
                };
                match self.buildings.place(&def, Pos::new(x, y), &mut self.grid, &mut self.wallet, self.clock_ms) {
                    Ok(uid) => vec![
                        Event::BuildingPlaced { uid, def_id, x, y },
                        Event::ResourcesChanged { wallet: wallet_map(&self.wallet) },
                    ],
                    Err(err) => vec![Event::Rejected { reason: err.to_string() }],
                }
            }
            Command::Advance { ms } => {
                self.clock_ms += ms;
                let ready = self.buildings.advance(self.clock_ms, &self.catalog);
                ready.into_iter().map(|uid| Event::ProductionReady { uid }).collect()
            }
            Command::Collect { uid } => {
                match self.buildings.collect(uid, self.clock_ms, &self.catalog, &mut self.wallet) {
                    Ok((resource, amount)) => vec![
                        Event::Collected { uid, resource, amount },
                        Event::ResourcesChanged { wallet: wallet_map(&self.wallet) },
                    ],
                    Err(err) => vec![Event::Rejected { reason: err.to_string() }],
                }
            }
        }
    }

    pub fn snapshot(&self) -> Snapshot {
        let objects = self
            .buildings
            .iter()
            .map(|building| {
                let def = self.catalog.get(&building.def_id);
                ObjectSnapshot {
                    uid: building.uid,
                    def_id: building.def_id.clone(),
                    name: def.map(|d| d.name.clone()).unwrap_or_else(|| building.def_id.clone()),
                    x: building.origin.x,
                    y: building.origin.y,
                    width: def.map(|d| d.width).unwrap_or(1),
                    height: def.map(|d| d.height).unwrap_or(1),
                    state: building.state,
                }
            })
            .collect();
        Snapshot { clock_ms: self.clock_ms, wallet: wallet_map(&self.wallet), objects }
    }

    pub fn seed_island(&mut self, raw: &str) -> Result<usize, SimError> {
        let island: Island = serde_json::from_str(raw)?;
        let mut placed = 0;
        for object in island.objects {
            let parts: Vec<i32> = object.position.split(',').filter_map(|p| p.trim().parse().ok()).collect();
            if parts.len() < 2 {
                continue;
            }
            let origin = Pos::new(parts[0], parts[1]);
            let def = self.catalog.get(&object.item_name).cloned().unwrap_or_else(|| empires_buildings::BuildingDef {
                id: object.item_name.clone(),
                name: object.item_name,
                width: 1,
                height: 1,
                cost: empires_economy::Cost::default(),
                build_ms: 0,
                production: None,
            });
            if self.buildings.insert_existing(&def, origin, &mut self.grid).is_some() {
                placed += 1;
            }
        }
        Ok(placed)
    }

    pub fn save(&self, store: &SaveStore, slot: i64) -> Result<(), SimError> {
        store.write(slot, SCHEMA_VERSION, self)?;
        Ok(())
    }

    pub fn load(store: &SaveStore, slot: i64) -> Result<Option<Self>, SimError> {
        Ok(store.read(slot)?)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use empires_buildings::{BuildingDef, Production};
    use empires_economy::Cost;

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

    fn engine() -> Engine {
        let mut engine = Engine::new(catalog(), Bounds::new(16, 16));
        engine.wallet.add(Resource::Wood, 20).unwrap();
        engine
    }

    #[test]
    fn place_and_snapshot() {
        let mut engine = engine();
        let events = engine.apply(Command::PlaceBuilding { def_id: "hut".into(), x: 1, y: 1 });
        assert!(matches!(events[0], Event::BuildingPlaced { uid: 0, .. }));
        assert_eq!(engine.wallet.get(Resource::Wood), 10);
        let snapshot = engine.snapshot();
        assert_eq!(snapshot.objects.len(), 1);
        assert_eq!(snapshot.objects[0].width, 2);
    }

    #[test]
    fn reject_insufficient_and_overlap() {
        let mut engine = engine();
        engine.apply(Command::PlaceBuilding { def_id: "hut".into(), x: 1, y: 1 });
        let events = engine.apply(Command::PlaceBuilding { def_id: "hut".into(), x: 2, y: 2 });
        assert!(matches!(events[0], Event::Rejected { .. }));
        assert_eq!(engine.snapshot().objects.len(), 1);
    }

    #[test]
    fn production_and_collect() {
        let mut engine = engine();
        engine.apply(Command::PlaceBuilding { def_id: "farm".into(), x: 0, y: 0 });
        engine.apply(Command::Advance { ms: 2500 });
        let events = engine.apply(Command::Collect { uid: 0 });
        assert!(matches!(events[0], Event::Collected { amount: 10, .. }));
        assert_eq!(engine.wallet.get(Resource::Coins), 10);
    }

    #[test]
    fn save_load_roundtrip() {
        let mut engine = engine();
        engine.apply(Command::PlaceBuilding { def_id: "hut".into(), x: 3, y: 3 });
        engine.apply(Command::Advance { ms: 500 });
        let store = SaveStore::open_memory().unwrap();
        engine.save(&store, 1).unwrap();
        let loaded = Engine::load(&store, 1).unwrap().unwrap();
        assert_eq!(loaded.clock_ms, 500);
        assert_eq!(loaded.snapshot().objects.len(), 1);
        assert_eq!(loaded.wallet.get(Resource::Wood), 10);
    }

    #[test]
    fn seed_island_places_known_and_unknown_items() {
        let mut engine = Engine::new(catalog(), Bounds::new(16, 16));
        let raw = r#"{"objects":[{"id":1,"itemName":"hut","position":"1,1,0"},{"id":2,"itemName":"rock","position":"5,5,0"}]}"#;
        assert_eq!(engine.seed_island(raw).unwrap(), 2);
        assert_eq!(engine.snapshot().objects.len(), 2);
    }
}
