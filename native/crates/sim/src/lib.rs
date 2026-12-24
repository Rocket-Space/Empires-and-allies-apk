use empires_buildings::{AdvanceReport, BuildError, BuildingState, Buildings, Catalog};
use empires_economy::{Resource, Wallet, ALL_RESOURCES};
use empires_progression::{
    MissionBook, MissionChange, MissionEvent, MissionSnapshot, MissionStatus, TutorialSnapshot, TutorialState,
};
use empires_save::{SaveError, SaveStore, SCHEMA_VERSION};
use empires_world::{Bounds, Grid, PlacementCell, Pos};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};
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
    Sync { now_unix_ms: u64 },
    Collect { uid: u64 },
    AvatarAction { action: String, uid: u64 },
    TrainUnit { uid: u64, unit_id: String },
    CollectUnit { uid: u64 },
    UpgradeBuilding { uid: u64 },
    PreviewPlacement { def_id: String, x: i32, y: i32 },
    RemoveBuilding { uid: u64 },
    RepairBuilding { uid: u64 },
    MoveBuilding { uid: u64, x: i32, y: i32 },
    MissionEvent { action: String, targets: Vec<String>, amount: i64 },
    ClaimMission { mission_id: String },
    TutorialEvent { event: String, param: String },
    SkipTutorial,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
pub enum Event {
    BuildingPlaced { uid: u64, def_id: String, x: i32, y: i32 },
    ConstructionComplete { uid: u64 },
    ResourcesChanged { wallet: BTreeMap<String, i64> },
    Collected { uid: u64, resource: Resource, amount: i64 },
    ProductionReady { uid: u64, resource: Resource, pending: i64 },
    UnitQueued { uid: u64, unit_id: String, ready_in_ms: u64 },
    UnitReady { uid: u64, unit_id: String },
    UnitCollected { uid: u64, unit_id: String, count: i64 },
    UpgradeStarted { uid: u64, level: u32, ready_in_ms: u64 },
    PlacementPreview { def_id: String, width: u32, height: u32, cells: Vec<PlacementCell> },
    ExpansionUnlocked { index: i32 },
    BuildingRemoved { uid: u64, def_id: String },
    RepairStarted { uid: u64, ready_in_ms: u64 },
    BuildingMoved { uid: u64, x: i32, y: i32 },
    MissionUpdated { mission_id: String, status: MissionStatus },
    MissionClaimed { mission_id: String, rewards: Vec<empires_progression::RewardDef> },
    TutorialAdvanced { index: usize, step_id: String, text: String, paused_reason: Option<String> },
    TutorialCompleted,
    TutorialSkipped,
    Rejected { reason: String },
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ObjectSnapshot {
    pub uid: u64,
    pub def_id: String,
    pub name: String,
    pub code: String,
    pub x: i32,
    pub y: i32,
    pub width: u32,
    pub height: u32,
    pub state: BuildingState,
    pub level: u32,
    pub pending: i64,
    pub ready_in_ms: u64,
    pub production_resource: Option<String>,
    pub production_amount: Option<i64>,
    pub training_unit: Option<String>,
    pub training_ready_in_ms: Option<u64>,
    pub removable: bool,
    pub repairable: bool,
    pub damaged: bool,
    pub build_phase: u8,
    pub build_steps_left: u32,
    pub build_phase_steps: u32,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Snapshot {
    pub clock_ms: u64,
    pub level: i64,
    pub xp: i64,
    pub wallet: BTreeMap<String, i64>,
    pub units: BTreeMap<String, i64>,
    pub inventory: BTreeMap<String, i64>,
    pub missions: Vec<MissionSnapshot>,
    pub tutorial: TutorialSnapshot,
    pub objects: Vec<ObjectSnapshot>,
    pub expansions: Vec<i32>,
    pub avatar: AvatarSnapshot,
    pub energy_ready_in_ms: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct AvatarSnapshot {
    pub x: f32,
    pub y: f32,
    pub dir: String,
    pub moving: bool,
    pub acting: bool,
    pub action_kind: String,
    pub target_x: i32,
    pub target_y: i32,
    pub progress: f32,
    pub phase: u8,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Engine {
    pub catalog: Catalog,
    pub grid: Grid,
    pub wallet: Wallet,
    pub buildings: Buildings,
    pub clock_ms: u64,
    #[serde(default)]
    pub last_seen_unix_ms: u64,
    #[serde(default)]
    pub level: i64,
    #[serde(default)]
    pub xp: i64,
    #[serde(default)]
    pub level_curve: Vec<i64>,
    #[serde(default)]
    pub units: BTreeMap<String, i64>,
    #[serde(default)]
    pub inventory: BTreeMap<String, i64>,
    #[serde(default)]
    pub missions: MissionBook,
    #[serde(default)]
    pub tutorial: TutorialState,
    #[serde(default)]
    pub completed_quest_trees: BTreeSet<String>,
    #[serde(default = "starting_expansions")]
    pub expansions: BTreeSet<i32>,
    #[serde(default)]
    pub last_energy_ms: u64,
    #[serde(default = "default_avatar_coord")]
    pub avatar_x: f32,
    #[serde(default = "default_avatar_coord")]
    pub avatar_y: f32,
    #[serde(default)]
    pub avatar_dir: String,
    #[serde(default)]
    pub avatar_target_uid: u64,
    #[serde(default)]
    pub avatar_target_x: i32,
    #[serde(default)]
    pub avatar_target_y: i32,
    #[serde(default)]
    pub avatar_action: String,
    #[serde(default)]
    pub avatar_action_started_ms: u64,
    #[serde(default)]
    pub avatar_phase: u8,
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

fn resource_key(resource: Resource) -> String {
    format!("{resource:?}").to_lowercase()
}

const STARTING_EXPANSION_INDEXES: [i32; 6] = [90, 91, 104, 105, 118, 119];

fn starting_expansions() -> BTreeSet<i32> {
    STARTING_EXPANSION_INDEXES.iter().copied().collect()
}

fn expansion_index(x: i32, y: i32) -> i32 {
    y.div_euclid(8) * 14 + x.div_euclid(8)
}

fn is_expansion_def(def_id: &str) -> bool {
    def_id.starts_with("expansion")
}

const ENERGY_REGEN_MS: u64 = 300_000;

const AVATAR_SPEED_CELLS_PER_SEC: f32 = 4.0;

const AVATAR_ACTION_MS: u64 = 2000;

fn energy_cap(level: i64) -> i64 {
    (25 + (level - 1).max(0)).min(50)
}

fn default_avatar_coord() -> f32 {
    56.0
}

fn screen_dir(dx: f32, dy: f32) -> String {
    let sx = dx - dy;
    let sy = dx + dy;
    let names = ["E", "SE", "S", "SW", "W", "NW", "N", "NE"];
    let mut index = (sy.atan2(sx) / std::f32::consts::FRAC_PI_4).round() as i32;
    if index < 0 {
        index += 8;
    }
    names[index as usize].to_string()
}

impl Engine {
    pub fn new(catalog: Catalog, bounds: Bounds, missions: MissionBook, tutorial: TutorialState) -> Self {
        let mut engine = Self {
            catalog,
            grid: Grid::new(bounds),
            wallet: Wallet::default(),
            buildings: Buildings::default(),
            clock_ms: 0,
            last_seen_unix_ms: 0,
            level: 1,
            xp: 0,
            level_curve: Vec::new(),
            units: BTreeMap::new(),
            inventory: BTreeMap::new(),
            missions,
            tutorial,
            completed_quest_trees: BTreeSet::new(),
            expansions: starting_expansions(),
            last_energy_ms: 0,
            avatar_x: 56.0,
            avatar_y: 56.0,
            avatar_dir: "SW".into(),
            avatar_target_uid: 0,
            avatar_target_x: 0,
            avatar_target_y: 0,
            avatar_action: String::new(),
            avatar_action_started_ms: 0,
            avatar_phase: 0,
        };
        engine.missions.refresh(engine.level, &engine.completed_quest_trees);
        engine.missions.activate_available(20);
        engine.ensure_tutorial_quest();
        engine
    }

    fn cell_unlocked(&self, x: i32, y: i32) -> bool {
        self.expansions.contains(&expansion_index(x, y))
    }

    fn footprint_unlocked(&self, origin: Pos, width: u32, height: u32) -> bool {
        (0..height as i32).all(|dy| (0..width as i32).all(|dx| self.cell_unlocked(origin.x + dx, origin.y + dy)))
    }

    fn adjacent_to_unlocked(&self, index: i32) -> bool {
        let cx = index % 14;
        let cy = index / 14;
        [(1, 0), (-1, 0), (0, 1), (0, -1)].iter().any(|(dx, dy)| {
            let (nx, ny) = (cx + dx, cy + dy);
            nx >= 0 && ny >= 0 && nx < 14 && ny < 14 && self.expansions.contains(&(ny * 14 + nx))
        })
    }

    pub fn install_progression(&mut self, missions: MissionBook, tutorial: TutorialState) {
        if self.missions.missions.is_empty() {
            self.missions = missions;
        }
        if self.tutorial.steps.is_empty() {
            self.tutorial = tutorial;
        }
        self.missions.refresh(self.level, &self.completed_quest_trees);
        self.missions.activate_available(20);
        self.ensure_tutorial_quest();
    }

    fn ensure_tutorial_quest(&mut self) {
        if let Some(quest) = self.tutorial.pending_quest() {
            self.missions.ensure_active(&quest);
        }
    }

    pub fn set_level_curve(&mut self, curve: Vec<i64>) {
        self.level_curve = curve;
        self.recompute_level();
    }

    fn add_xp(&mut self, amount: i64) {
        self.xp = self.xp.saturating_add(amount.max(0));
        self.recompute_level();
    }

    fn recompute_level(&mut self) {
        let mut level = 1;
        for (index, threshold) in self.level_curve.iter().enumerate() {
            if self.xp >= *threshold {
                level = index as i64 + 1;
            } else {
                break;
            }
        }
        if level > self.level {
            self.level = level;
            self.missions.refresh(self.level, &self.completed_quest_trees);
            self.missions.activate_available(20);
        }
    }

    pub fn sync(&mut self, now_unix_ms: u64) -> Vec<Event> {
        if self.last_seen_unix_ms == 0 {
            self.last_seen_unix_ms = now_unix_ms;
            return Vec::new();
        }
        let elapsed = now_unix_ms.saturating_sub(self.last_seen_unix_ms);
        self.last_seen_unix_ms = now_unix_ms;
        if elapsed == 0 {
            Vec::new()
        } else {
            self.advance(elapsed)
        }
    }

    fn advance(&mut self, ms: u64) -> Vec<Event> {
        self.clock_ms = self.clock_ms.saturating_add(ms);
        let report = self.buildings.advance(self.clock_ms, &self.catalog);
        let mut events = Vec::new();
        self.emit_advance(&report, &mut events);
        self.advance_avatar(ms, &mut events);
        self.advance_energy(&mut events);
        events
    }

    fn emit_advance(&mut self, report: &AdvanceReport, events: &mut Vec<Event>) {
        for uid in &report.construction_complete {
            events.push(Event::ConstructionComplete { uid: *uid });
            let info = self.buildings.get(*uid).map(|building| {
                (building.def_id.clone(), self.catalog.get(&building.def_id).map(|def| def.code.clone()).unwrap_or_default())
            });
            if let Some((def_id, code)) = info {
                events.extend(self.tutorial_event("build_complete", &code));
                events.extend(self.tutorial_event("object_built", &code));
                events.extend(self.mission_event("finishBuilding", vec![def_id, code], 1));
            }
        }
        for uid in &report.production_ready {
            let info = self.buildings.get(*uid).and_then(|building| {
                self.catalog
                    .get(&building.def_id)
                    .and_then(|def| def.production.as_ref())
                    .map(|production| (production.resource, building.pending))
            });
            if let Some((resource, pending)) = info {
                events.push(Event::ProductionReady { uid: *uid, resource, pending });
            }
        }
        for uid in &report.training_complete {
            let unit_id = self.buildings.get(*uid).and_then(|building| building.training.as_ref().map(|job| job.unit_id.clone()));
            if let Some(unit_id) = unit_id {
                events.push(Event::UnitReady { uid: *uid, unit_id });
            }
        }
    }

    fn mission_event(&mut self, action: &str, targets: Vec<String>, amount: i64) -> Vec<Event> {
        let changes = self.missions.apply_event(&MissionEvent { action: action.to_string(), targets, amount });
        self.mission_changes(changes)
    }

    fn mission_changes(&mut self, changes: Vec<MissionChange>) -> Vec<Event> {
        let mut events = Vec::new();
        let mut completed = Vec::new();
        for change in changes {
            events.push(Event::MissionUpdated { mission_id: change.mission_id.clone(), status: change.status });
            if change.status == MissionStatus::Completed {
                completed.push(change.mission_id.clone());
                events.extend(self.tutorial_event("quest_completion", &change.mission_id));
            }
        }
        for id in completed {
            self.completed_quest_trees.insert(id.clone());
            if let Some((prefix, _)) = id.rsplit_once('_') {
                self.completed_quest_trees.insert(prefix.to_string());
            }
        }
        if !self.completed_quest_trees.is_empty() {
            self.missions.refresh(self.level, &self.completed_quest_trees);
        }
        self.missions.activate_available(20);
        events
    }

    fn mission_context(&self) -> empires_progression::MissionContext {
        let mut inventory = self.inventory.clone();
        for (unit, count) in &self.units {
            *inventory.entry(unit.clone()).or_insert(0) += count;
        }
        empires_progression::MissionContext {
            inventory,
            placed: self
                .buildings
                .iter()
                .map(|building| empires_progression::PlacedObject {
                    id: building.def_id.clone(),
                    code: self.catalog.get(&building.def_id).map(|def| def.code.clone()).unwrap_or_default(),
                    state: format!("{:?}", building.state),
                })
                .collect(),
        }
    }

    fn reconcile_missions(&mut self) -> Vec<Event> {
        let context = self.mission_context();
        let changes = self.missions.reconcile(&context);
        self.mission_changes(changes)
    }

    fn tutorial_event(&mut self, event: &str, param: &str) -> Vec<Event> {
        let transition = self.tutorial.on_event(event, param);
        if !transition.advanced {
            return Vec::new();
        }
        self.ensure_tutorial_quest();
        let snapshot = self.tutorial.snapshot();
        let mut events = vec![Event::TutorialAdvanced {
            index: transition.index,
            step_id: transition.step_id,
            text: snapshot.text,
            paused_reason: transition.paused,
        }];
        if transition.completed {
            events.push(Event::TutorialCompleted);
        }
        events
    }

    pub fn apply(&mut self, command: Command) -> Vec<Event> {
        let mut events = match command {
            Command::PlaceBuilding { def_id, x, y } => self.place(&def_id, x, y),
            Command::Advance { ms } => self.advance(ms),
            Command::Sync { now_unix_ms } => self.sync(now_unix_ms),
            Command::Collect { uid } => self.collect(uid),
            Command::TrainUnit { uid, unit_id } => self.train(uid, &unit_id),
            Command::CollectUnit { uid } => self.collect_unit(uid),
            Command::AvatarAction { action, uid } => self.avatar_action(&action, uid),
            Command::UpgradeBuilding { uid } => self.upgrade(uid),
            Command::PreviewPlacement { def_id, x, y } => self.preview(&def_id, x, y),
            Command::RemoveBuilding { uid } => self.remove(uid),
            Command::RepairBuilding { uid } => self.repair(uid),
            Command::MoveBuilding { uid, x, y } => self.move_building(uid, x, y),
            Command::MissionEvent { action, targets, amount } => self.mission_event(&action, targets, amount),
            Command::ClaimMission { mission_id } => self.claim(&mission_id),
            Command::TutorialEvent { event, param } => self.tutorial_event(&event, &param),
            Command::SkipTutorial => {
                self.tutorial.skip();
                vec![Event::TutorialSkipped]
            }
        };
        events.extend(self.reconcile_missions());
        events
    }

    fn place(&mut self, def_id: &str, x: i32, y: i32) -> Vec<Event> {
        let Some(def) = self.catalog.get(def_id).cloned() else {
            return vec![Event::Rejected { reason: format!("unknown building {def_id}") }];
        };
        if is_expansion_def(def_id) {
            return self.place_expansion(&def, x, y);
        }
        if !self.footprint_unlocked(Pos::new(x, y), def.width, def.height) {
            return vec![Event::Rejected { reason: "expansion_locked".into() }];
        }
        let unit_placement = self.units.get(def_id).copied().unwrap_or(0) > 0;
        if unit_placement {
            self.wallet.grant(&def.cost);
        }
        match self.buildings.place(&def, Pos::new(x, y), &mut self.grid, &mut self.wallet, self.clock_ms) {
            Ok(uid) => {
                if unit_placement {
                    if let Some(count) = self.units.get_mut(def_id) {
                        *count -= 1;
                        if *count <= 0 {
                            self.units.remove(def_id);
                        }
                    }
                }
                let mut events = vec![
                    Event::BuildingPlaced { uid, def_id: def.id.clone(), x, y },
                    Event::ResourcesChanged { wallet: wallet_map(&self.wallet) },
                ];
                events.extend(self.tutorial_event("market_buy_click", &def.code));
                events.extend(self.tutorial_event("object_placed_client", &def.code));
                events.extend(self.tutorial_event("object_placed", &def.code));
                events.extend(self.mission_event("place", vec![def.id.clone(), def.code.clone()], 1));
                for entry in def.cost.entries() {
                    events.extend(self.mission_event("spend", vec![resource_key(entry.resource)], entry.value));
                }
                events
            }
            Err(err) => {
                if unit_placement {
                    let _ = self.wallet.spend(&def.cost);
                }
                vec![Event::Rejected { reason: err.to_string() }]
            }
        }
    }

    fn place_expansion(&mut self, def: &empires_buildings::BuildingDef, x: i32, y: i32) -> Vec<Event> {
        let index = expansion_index(x, y);
        if self.expansions.contains(&index) || !self.adjacent_to_unlocked(index) {
            return vec![Event::Rejected { reason: "expansion_locked".into() }];
        }
        let bought = self.expansions.len().saturating_sub(STARTING_EXPANSION_INDEXES.len());
        let multiplier = 1.5f64.powi(bought as i32);
        let scaled = empires_economy::Cost::new(
            def.cost.entries().iter().map(|entry| {
                (entry.resource, (entry.value as f64 * multiplier).round() as i64)
            }),
        );
        match self.wallet.spend(&scaled) {
            Ok(()) => {
                self.expansions.insert(index);
                vec![
                    Event::ExpansionUnlocked { index },
                    Event::ResourcesChanged { wallet: wallet_map(&self.wallet) },
                ]
            }
            Err(err) => vec![Event::Rejected { reason: err.to_string() }],
        }
    }

    fn is_clearable(&self, building: &empires_buildings::Building) -> bool {
        if building.state == BuildingState::Damaged {
            return true;
        }
        self.catalog
            .get(&building.def_id)
            .map(|def| {
                !def.non_removable
                    && (def.store_type.is_empty()
                        || (def.store_type == "Buildable" && def.subtype == "prop"))
            })
            .unwrap_or(true)
    }

    fn spend_energy(&mut self, amount: i64) -> Result<(), String> {
        if self.wallet.get(Resource::Energy) < amount {
            return Err("no_energy".into());
        }
        self.wallet
            .spend(&empires_economy::Cost::new([(Resource::Energy, amount)]))
            .map_err(|err| err.to_string())
    }

    fn advance_energy(&mut self, events: &mut Vec<Event>) {
        let cap = energy_cap(self.level);
        if self.wallet.get(Resource::Energy) >= cap {
            self.last_energy_ms = self.clock_ms;
            return;
        }
        if self.last_energy_ms == 0 {
            self.last_energy_ms = self.clock_ms;
            return;
        }
        let mut gained = false;
        while self.wallet.get(Resource::Energy) < cap && self.clock_ms.saturating_sub(self.last_energy_ms) >= ENERGY_REGEN_MS {
            if self.wallet.add(Resource::Energy, 1).is_ok() {
                gained = true;
            }
            self.last_energy_ms += ENERGY_REGEN_MS;
        }
        if self.wallet.get(Resource::Energy) >= cap {
            self.last_energy_ms = self.clock_ms;
        }
        if gained {
            events.push(Event::ResourcesChanged { wallet: wallet_map(&self.wallet) });
        }
    }

    fn clear_avatar_order(&mut self) {
        self.avatar_action.clear();
        self.avatar_action_started_ms = 0;
        self.avatar_target_uid = 0;
    }

    fn avatar_stand_cell(&self, origin: Pos, width: u32, height: u32) -> Option<(i32, i32)> {
        let w = width as i32;
        let h = height as i32;
        let mut candidates = Vec::new();
        for x in origin.x..origin.x + w {
            candidates.push((x, origin.y + h));
        }
        for x in origin.x..origin.x + w {
            candidates.push((x, origin.y - 1));
        }
        for y in origin.y..origin.y + h {
            candidates.push((origin.x - 1, y));
        }
        for y in origin.y..origin.y + h {
            candidates.push((origin.x + w, y));
        }
        candidates.into_iter().find(|(x, y)| {
            let pos = Pos::new(*x, *y);
            self.grid.bounds().contains(pos) && self.cell_unlocked(*x, *y) && !self.grid.is_occupied(pos)
        })
    }

    fn grant_remove_yields(&mut self, def: &empires_buildings::BuildingDef) -> bool {
        let mut changed = false;
        for (amount, resource) in [
            (def.produces_wood, Resource::Wood),
            (def.produces_oil, Resource::Oil),
            (def.produces_rare, Resource::Aluminum),
        ] {
            if amount > 0 && self.wallet.add(resource, amount).is_ok() {
                changed = true;
            }
        }
        if def.produces_xp > 0 {
            self.add_xp(def.produces_xp);
        }
        changed
    }

    fn avatar_action(&mut self, action: &str, uid: u64) -> Vec<Event> {
        if !self.avatar_action.is_empty() {
            return vec![Event::Rejected { reason: "avatar_busy".into() }];
        }
        let Some(building) = self.buildings.get(uid).cloned() else {
            return vec![Event::Rejected { reason: format!("unknown building {uid}") }];
        };
        let valid = match action {
            "remove" => self.is_clearable(&building),
            "collect" => building.pending > 0,
            "step" => building.state == BuildingState::Constructing && building.build_phase < 3,
            _ => false,
        };
        if !valid {
            return vec![Event::Rejected { reason: "avatar_invalid_action".into() }];
        }
        if self.wallet.get(Resource::Energy) < 1 {
            return vec![Event::Rejected { reason: "no_energy".into() }];
        }
        let (width, height) = self.catalog.get(&building.def_id).map(|def| (def.width, def.height)).unwrap_or((1, 1));
        let Some((tx, ty)) = self.avatar_stand_cell(building.origin, width, height) else {
            return vec![Event::Rejected { reason: "no_space".into() }];
        };
        self.avatar_target_uid = uid;
        self.avatar_target_x = tx;
        self.avatar_target_y = ty;
        self.avatar_action = action.to_string();
        self.avatar_action_started_ms = 0;
        self.avatar_phase = building.build_phase;
        Vec::new()
    }

    fn advance_avatar(&mut self, ms: u64, events: &mut Vec<Event>) {
        if self.avatar_action.is_empty() {
            return;
        }
        if self.avatar_action_started_ms == 0 {
            let dx = self.avatar_target_x as f32 + 0.5 - self.avatar_x;
            let dy = self.avatar_target_y as f32 + 0.5 - self.avatar_y;
            let dist = (dx * dx + dy * dy).sqrt();
            if dist > 0.02 {
                let step = (ms as f32 / 1000.0) * AVATAR_SPEED_CELLS_PER_SEC;
                let t = (step / dist).min(1.0);
                self.avatar_x += dx * t;
                self.avatar_y += dy * t;
                self.avatar_dir = screen_dir(dx, dy);
                return;
            }
            if self.avatar_action != "collect" && self.spend_energy(1).is_err() {
                self.clear_avatar_order();
                return;
            }
            if let Some(building) = self.buildings.get(self.avatar_target_uid) {
                let (w, h) = self
                    .catalog
                    .get(&building.def_id)
                    .map(|def| (def.width as i32, def.height as i32))
                    .unwrap_or((1, 1));
                let face_dx = building.origin.x as f32 + w as f32 / 2.0 - self.avatar_x;
                let face_dy = building.origin.y as f32 + h as f32 / 2.0 - self.avatar_y;
                self.avatar_dir = screen_dir(face_dx, face_dy);
            }
            self.avatar_action_started_ms = self.clock_ms;
            return;
        }
        if self.clock_ms.saturating_sub(self.avatar_action_started_ms) >= AVATAR_ACTION_MS {
            let action = std::mem::take(&mut self.avatar_action);
            let uid = self.avatar_target_uid;
            self.avatar_action_started_ms = 0;
            self.avatar_target_uid = 0;
            match action.as_str() {
                "remove" => {
                    let def = self.buildings.get(uid).and_then(|building| self.catalog.get(&building.def_id).cloned());
                    let changed = def.as_ref().map(|d| self.grant_remove_yields(d)).unwrap_or(false);
                    events.extend(self.remove(uid));
                    if changed {
                        events.push(Event::ResourcesChanged { wallet: wallet_map(&self.wallet) });
                    }
                }
                "collect" => events.extend(self.collect(uid)),
                "step" => {
                    if self.buildings.advance_step(uid, &self.catalog).is_ok() {
                        self.add_xp(1);
                    }
                }
                _ => {}
            }
        }
    }

    fn collect(&mut self, uid: u64) -> Vec<Event> {
        if let Err(reason) = self.spend_energy(1) {
            return vec![Event::Rejected { reason }];
        }
        match self.buildings.collect(uid, &self.catalog, &mut self.wallet) {
            Ok((resource, amount)) => {
                let mut events = vec![
                    Event::Collected { uid, resource, amount },
                    Event::ResourcesChanged { wallet: wallet_map(&self.wallet) },
                ];
                events.extend(self.mission_event("harvest", vec![resource_key(resource)], amount));
                events.extend(self.mission_event("resourceAdded", vec![resource_key(resource)], amount));
                events
            }
            Err(err) => {
                self.wallet.add(Resource::Energy, 1).ok();
                vec![Event::Rejected { reason: err.to_string() }]
            }
        }
    }

    fn train(&mut self, uid: u64, unit_id: &str) -> Vec<Event> {
        match self.buildings.train(uid, unit_id, self.clock_ms, &self.catalog, &mut self.wallet) {
            Ok(job) => {
                let mut events = vec![
                    Event::UnitQueued { uid, unit_id: job.unit_id.clone(), ready_in_ms: job.finish_at_ms.saturating_sub(self.clock_ms) },
                    Event::ResourcesChanged { wallet: wallet_map(&self.wallet) },
                ];
                events.extend(self.mission_event("build", vec![unit_id.to_string()], 1));
                events
            }
            Err(err) => vec![Event::Rejected { reason: err.to_string() }],
        }
    }

    fn collect_unit(&mut self, uid: u64) -> Vec<Event> {
        match self.buildings.collect_training(uid, self.clock_ms, &self.catalog) {
            Ok(unit_id) => {
                *self.units.entry(unit_id.clone()).or_insert(0) += 1;
                vec![Event::UnitCollected { uid, unit_id: unit_id.clone(), count: self.units[&unit_id] }]
            }
            Err(err) => vec![Event::Rejected { reason: err.to_string() }],
        }
    }

    fn upgrade(&mut self, uid: u64) -> Vec<Event> {
        match self.buildings.upgrade(uid, self.clock_ms, &self.catalog, &mut self.wallet) {
            Ok(level) => {
                let ready = self.buildings.get(uid).map(|building| building.ready_at_ms.saturating_sub(self.clock_ms)).unwrap_or(0);
                vec![
                    Event::UpgradeStarted { uid, level, ready_in_ms: ready },
                    Event::ResourcesChanged { wallet: wallet_map(&self.wallet) },
                ]
            }
            Err(err) => vec![Event::Rejected { reason: err.to_string() }],
        }
    }

    fn preview(&self, def_id: &str, x: i32, y: i32) -> Vec<Event> {
        let Some(def) = self.catalog.get(def_id) else {
            return vec![Event::Rejected { reason: format!("unknown building {def_id}") }];
        };
        if is_expansion_def(def_id) {
            let index = expansion_index(x, y);
            let valid = !self.expansions.contains(&index) && self.adjacent_to_unlocked(index);
            let block_x = x.div_euclid(8) * 8;
            let block_y = y.div_euclid(8) * 8;
            let mut cells = self.grid.placement_cells(Pos::new(block_x, block_y), (8, 8));
            cells.iter_mut().for_each(|cell| cell.valid = valid);
            return vec![Event::PlacementPreview { def_id: def.id.clone(), width: 8, height: 8, cells }];
        }
        let mut cells = self.grid.placement_cells(Pos::new(x, y), (def.width, def.height));
        {
            cells.iter_mut().for_each(|cell| cell.valid = cell.valid && self.cell_unlocked(cell.x, cell.y));
        }
        vec![Event::PlacementPreview { def_id: def.id.clone(), width: def.width, height: def.height, cells }]
    }

    fn remove(&mut self, uid: u64) -> Vec<Event> {
        match self.buildings.remove(uid, &mut self.grid, &self.catalog) {
            Ok(building) => vec![Event::BuildingRemoved { uid, def_id: building.def_id }],
            Err(err) => vec![Event::Rejected { reason: err.to_string() }],
        }
    }

    fn repair(&mut self, uid: u64) -> Vec<Event> {
        match self.buildings.repair(uid, self.clock_ms, &self.catalog, &mut self.wallet) {
            Ok(ready_at) => vec![
                Event::RepairStarted { uid, ready_in_ms: ready_at.saturating_sub(self.clock_ms) },
                Event::ResourcesChanged { wallet: wallet_map(&self.wallet) },
            ],
            Err(err) => vec![Event::Rejected { reason: err.to_string() }],
        }
    }

    fn move_building(&mut self, uid: u64, x: i32, y: i32) -> Vec<Event> {
        let footprint = self.buildings.get(uid).and_then(|building| {
            self.catalog.get(&building.def_id).map(|def| (def.width, def.height))
        });
        if let Some((width, height)) = footprint {
            if !self.footprint_unlocked(Pos::new(x, y), width, height) {
                return vec![Event::Rejected { reason: "expansion_locked".into() }];
            }
        }
        match self.buildings.relocate(uid, Pos::new(x, y), &mut self.grid, &self.catalog) {
            Ok(()) => vec![Event::BuildingMoved { uid, x, y }],
            Err(err) => vec![Event::Rejected { reason: err.to_string() }],
        }
    }

    fn claim(&mut self, mission_id: &str) -> Vec<Event> {
        match self.missions.claim(mission_id, &mut self.wallet) {
            Ok(rewards) => {
                for reward in &rewards {
                    if reward.kind == "item" && !reward.item.is_empty() {
                        *self.inventory.entry(reward.item.clone()).or_insert(0) += reward.count;
                    }
                    if reward.kind == "xp" {
                        self.add_xp(reward.count);
                    }
                }
                vec![
                    Event::MissionClaimed { mission_id: mission_id.to_string(), rewards },
                    Event::ResourcesChanged { wallet: wallet_map(&self.wallet) },
                ]
            }
            Err(err) => vec![Event::Rejected { reason: err.to_string() }],
        }
    }

    pub fn snapshot(&self) -> Snapshot {
        let objects = self
            .buildings
            .iter()
            .map(|building| {
                let def = self.catalog.get(&building.def_id);
                let production = def.and_then(|entry| entry.production.as_ref());
                ObjectSnapshot {
                    uid: building.uid,
                    def_id: building.def_id.clone(),
                    name: def.map(|entry| entry.name.clone()).unwrap_or_else(|| building.def_id.clone()),
                    code: def.map(|entry| entry.code.clone()).unwrap_or_default(),
                    x: building.origin.x,
                    y: building.origin.y,
                    width: def.map(|entry| entry.width).unwrap_or(1),
                    height: def.map(|entry| entry.height).unwrap_or(1),
                    state: building.state,
                    level: building.level,
                    pending: building.pending,
                    ready_in_ms: building.ready_at_ms.saturating_sub(self.clock_ms),
                    production_resource: production.map(|entry| resource_key(entry.resource)),
                    production_amount: production.map(|entry| entry.amount),
                    training_unit: building.training.as_ref().map(|job| job.unit_id.clone()),
                    training_ready_in_ms: building.training.as_ref().map(|job| job.finish_at_ms.saturating_sub(self.clock_ms)),
                    removable: self.is_clearable(building),
                    repairable: building.state == BuildingState::Damaged,
                    damaged: building.state == BuildingState::Damaged,
                    build_phase: building.build_phase,
                    build_steps_left: building.build_steps_left,
                    build_phase_steps: def.map(|entry| match building.build_phase {
                        0 => entry.clear_steps,
                        1 => entry.build_steps,
                        2 => entry.final_steps,
                        _ => 0,
                    }).unwrap_or(0),
                }
            })
            .collect();
        Snapshot {
            clock_ms: self.clock_ms,
            level: self.level,
            xp: self.xp,
            wallet: wallet_map(&self.wallet),
            units: self.units.clone(),
            inventory: self.inventory.clone(),
            missions: self.missions.active_snapshots(),
            tutorial: self.tutorial.snapshot(),
            objects,
            expansions: self.expansions.iter().copied().collect(),
            avatar: AvatarSnapshot {
                x: self.avatar_x,
                y: self.avatar_y,
                dir: if self.avatar_dir.is_empty() { "SW".into() } else { self.avatar_dir.clone() },
                moving: !self.avatar_action.is_empty() && self.avatar_action_started_ms == 0,
                acting: !self.avatar_action.is_empty() && self.avatar_action_started_ms > 0,
                action_kind: self.avatar_action.clone(),
                target_x: self.avatar_target_x,
                target_y: self.avatar_target_y,
                progress: if self.avatar_action_started_ms > 0 {
                    ((self.clock_ms.saturating_sub(self.avatar_action_started_ms) as f32) / AVATAR_ACTION_MS as f32).clamp(0.0, 1.0)
                } else {
                    0.0
                },
                phase: self.avatar_phase,
            },
            energy_ready_in_ms: if self.wallet.get(Resource::Energy) >= energy_cap(self.level) {
                0
            } else if self.last_energy_ms == 0 {
                ENERGY_REGEN_MS
            } else {
                ENERGY_REGEN_MS.saturating_sub(self.clock_ms.saturating_sub(self.last_energy_ms)).min(ENERGY_REGEN_MS)
            },
        }
    }

    pub fn seed_island(&mut self, raw: &str) -> Result<usize, SimError> {
        let island: Island = serde_json::from_str(raw)?;
        let mut placed = 0;
        for object in island.objects {
            let parts: Vec<i32> = object.position.split(',').filter_map(|part| part.trim().parse().ok()).collect();
            if parts.len() < 2 {
                continue;
            }
            let origin = Pos::new(parts[0], parts[1]);
            let item_name = object.item_name.clone();
            let def = self.catalog.get(&object.item_name).cloned().unwrap_or_else(|| empires_buildings::BuildingDef {
                id: object.item_name.clone(),
                name: object.item_name,
                width: 1,
                height: 1,
                ..Default::default()
            });
            if let Some(uid) = self.buildings.insert_existing(&def, origin, &mut self.grid) {
                if item_name.to_lowercase().contains("damaged") {
                    self.buildings.mark_damaged(uid);
                }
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
    use empires_buildings::{BuildingDef, Production, Trainable};
    use empires_economy::Cost;
    use empires_progression::{MissionDef, TaskDef, TutorialFunc, TutorialStepDef};
    use std::path::Path;

    fn catalog() -> Catalog {
        let mut catalog = Catalog::default();
        catalog.insert(BuildingDef {
            id: "hut".into(),
            name: "Small Island Hut".into(),
            code: "H16".into(),
            width: 2,
            height: 2,
            cost: Cost::new([(Resource::Wood, 10)]),
            build_ms: 0,
            ..Default::default()
        });
        catalog.insert(BuildingDef {
            id: "farm".into(),
            name: "Farm".into(),
            code: "F01".into(),
            width: 2,
            height: 2,
            cost: Cost::new([(Resource::Wood, 5)]),
            production: Some(Production { resource: Resource::Coins, amount: 5, interval_ms: 1000, capacity: 0 }),
            ..Default::default()
        });
        catalog.insert(BuildingDef {
            id: "barracks".into(),
            name: "Barracks".into(),
            code: "Z11".into(),
            width: 2,
            height: 2,
            cost: Cost::new([(Resource::Wood, 5)]),
            build_ms: 1000,
            trains: vec![Trainable { unit_id: "infantry".into(), cost: Cost::new([(Resource::Coins, 10)]), train_ms: 500 }],
            ..Default::default()
        });
        catalog
    }

    fn engine() -> Engine {
        let mut engine = Engine::new(catalog(), Bounds::new(16, 16), MissionBook::default(), TutorialState::default());
        engine.expansions = (0..196).collect();
        engine.wallet.add(Resource::Wood, 20).unwrap();
        engine.wallet.add(Resource::Coins, 100).unwrap();
        engine.wallet.add(Resource::Energy, 25).unwrap();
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
        assert_eq!(engine.wallet.get(Resource::Coins), 110);
        assert!(matches!(engine.apply(Command::Collect { uid: 0 })[0], Event::Rejected { .. }));
    }

    #[test]
    fn wall_clock_resumes_production() {
        let mut engine = engine();
        engine.apply(Command::PlaceBuilding { def_id: "farm".into(), x: 0, y: 0 });
        engine.apply(Command::Sync { now_unix_ms: 1_000_000 });
        engine.apply(Command::Sync { now_unix_ms: 1_003_500 });
        let events = engine.apply(Command::Collect { uid: 0 });
        assert!(matches!(events[0], Event::Collected { amount: 15, .. }));
    }

    #[test]
    fn training_is_not_duplicated() {
        let mut engine = engine();
        engine.apply(Command::PlaceBuilding { def_id: "barracks".into(), x: 0, y: 0 });
        engine.apply(Command::Advance { ms: 1000 });
        let queued = engine.apply(Command::TrainUnit { uid: 0, unit_id: "infantry".into() });
        assert!(matches!(queued[0], Event::UnitQueued { .. }));
        engine.apply(Command::Advance { ms: 600 });
        let collected = engine.apply(Command::CollectUnit { uid: 0 });
        assert!(matches!(collected[0], Event::UnitCollected { count: 1, .. }));
        assert!(matches!(engine.apply(Command::CollectUnit { uid: 0 })[0], Event::Rejected { .. }));
        assert_eq!(engine.units["infantry"], 1);
    }

    #[test]
    fn mission_progress_and_claim_once() {
        let missions = MissionBook::new(vec![MissionDef {
            id: "Q1".into(),
            title: "First".into(),
            tasks: vec![TaskDef { id: "Q1:0".into(), action: "place".into(), required: 1, targets: BTreeMap::from([("item".into(), "H16".into())]), ..Default::default() }],
            rewards: vec![empires_progression::RewardDef { kind: "coins".into(), count: 25, item: String::new() }],
            ..Default::default()
        }]);
        let mut engine = Engine::new(catalog(), Bounds::new(16, 16), missions, TutorialState::default());
        engine.expansions = (0..196).collect();
        engine.wallet.add(Resource::Wood, 20).unwrap();
        engine.wallet.add(Resource::Coins, 100).unwrap();
        engine.missions.refresh(1, &BTreeSet::new());
        engine.missions.activate("Q1");
        let events = engine.apply(Command::PlaceBuilding { def_id: "hut".into(), x: 1, y: 1 });
        assert!(events.iter().any(|event| matches!(event, Event::MissionUpdated { status: MissionStatus::Completed, .. })));
        let claimed = engine.apply(Command::ClaimMission { mission_id: "Q1".into() });
        assert!(matches!(claimed[0], Event::MissionClaimed { .. }));
        assert_eq!(engine.wallet.get(Resource::Coins), 125);
        assert!(matches!(engine.apply(Command::ClaimMission { mission_id: "Q1".into() })[0], Event::Rejected { .. }));
    }

    #[test]
    fn tutorial_persists_and_advances() {
        let tutorial = TutorialState::new(vec![
            TutorialStepDef { id: "one".into(), funcs: vec![TutorialFunc { name: "waitForObjectPlaced".into(), param: "Z11".into() }], ..Default::default() },
            TutorialStepDef { id: "two".into(), funcs: vec![TutorialFunc { name: "waitForObjectSelected".into(), param: "Z11".into() }], ..Default::default() },
        ]);
        let mut engine = Engine::new(catalog(), Bounds::new(16, 16), MissionBook::default(), tutorial);
        engine.expansions = (0..196).collect();
        engine.wallet.add(Resource::Wood, 20).unwrap();
        engine.apply(Command::PlaceBuilding { def_id: "barracks".into(), x: 0, y: 0 });
        assert_eq!(engine.tutorial.index, 1);
        let store = SaveStore::open_memory().unwrap();
        engine.save(&store, 1).unwrap();
        let loaded = Engine::load(&store, 1).unwrap().unwrap();
        assert_eq!(loaded.tutorial.index, 1);
    }

    #[test]
    fn real_tutorial_flow_reaches_first_pause() {
        let base = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../../android-native/app/src/main/assets/game-data");
        let catalog = Catalog::from_json(&std::fs::read_to_string(base.join("buildings.json")).unwrap()).unwrap();
        let missions = MissionBook::from_json(&std::fs::read_to_string(base.join("missions.json")).unwrap()).unwrap();
        let steps: Vec<TutorialStepDef> = serde_json::from_str(&std::fs::read_to_string(base.join("tutorial.json")).unwrap()).unwrap();
        let mut engine = Engine::new(catalog, Bounds::new(200, 200), missions, TutorialState::new(steps));
        engine.expansions = (0..196).collect();
        engine.wallet.add(Resource::Coins, 1_000_000_000).unwrap();
        engine.wallet.add(Resource::Wood, 1_000_000).unwrap();
        engine.wallet.add(Resource::Oil, 1_000_000).unwrap();
        let mut placed = false;
        for _ in 0..40 {
            if !engine.tutorial.active {
                break;
            }
            let waiting = engine.tutorial.snapshot().waiting;
            if waiting.iter().any(|wait| wait == "quest_completion") {
                if !placed {
                    engine.apply(Command::PlaceBuilding { def_id: "Barracks 01".into(), x: 0, y: 0 });
                    placed = true;
                }
                if let Some(building) = engine.snapshot().objects.iter().find(|object| object.def_id == "Barracks 01") {
                    let uid = building.uid;
                    for _ in 0..3 {
                        engine.buildings.advance_step(uid, &engine.catalog).ok();
                    }
                }
                engine.apply(Command::Advance { ms: 120_000 });
            } else if waiting.iter().any(|wait| matches!(wait.as_str(), "market_buy_click" | "object_placed_client" | "object_placed")) {
                if !placed {
                    engine.apply(Command::PlaceBuilding { def_id: "Barracks 01".into(), x: 0, y: 0 });
                    placed = true;
                } else {
                    engine.apply(Command::TutorialEvent { event: "object_placed".into(), param: "Z11".into() });
                }
            } else if waiting.iter().any(|wait| wait == "object_selected") {
                engine.apply(Command::TutorialEvent { event: "object_selected".into(), param: "Z11".into() });
            } else if waiting.iter().any(|wait| matches!(wait.as_str(), "store_click" | "episode_continue" | "speech_popup_continue" | "task_click" | "contract_screen_loaded")) {
                let event = waiting.iter().find(|wait| matches!(wait.as_str(), "store_click" | "episode_continue" | "speech_popup_continue" | "task_click" | "contract_screen_loaded")).unwrap().clone();
                engine.apply(Command::TutorialEvent { event, param: String::new() });
            } else if waiting.iter().any(|wait| wait == "contract_market_buy_click") {
                let uid = engine.snapshot().objects.iter().find(|object| object.def_id == "Barracks 01").map(|object| object.uid).unwrap();
                let unit = engine.catalog.get("Barracks 01").unwrap().trains.iter().min_by_key(|entry| entry.train_ms).unwrap().unit_id.clone();
                engine.apply(Command::TrainUnit { uid, unit_id: unit });
                engine.apply(Command::TutorialEvent { event: "contract_market_buy_click".into(), param: String::new() });
            } else {
                break;
            }
        }
        assert!(engine.tutorial.index >= 13, "tutorial se detuvo en {}", engine.tutorial.index);
        assert!(!engine.tutorial.active);
    }

    #[test]
    fn move_building_releases_old_space() {
        let mut engine = engine();
        engine.apply(Command::PlaceBuilding { def_id: "hut".into(), x: 1, y: 1 });
        let moved = engine.apply(Command::MoveBuilding { uid: 0, x: 5, y: 5 });
        assert!(matches!(moved[0], Event::BuildingMoved { uid: 0, .. }));
        let snapshot = engine.snapshot();
        assert_eq!(snapshot.objects[0].x, 5);
        let preview = engine.apply(Command::PreviewPlacement { def_id: "hut".into(), x: 1, y: 1 });
        let Event::PlacementPreview { cells, .. } = &preview[0] else {
            panic!("expected preview");
        };
        assert!(cells.iter().all(|cell| cell.valid));
    }

    #[test]
    fn preview_remove_and_repair() {        let mut engine = engine();
        engine.apply(Command::PlaceBuilding { def_id: "hut".into(), x: 1, y: 1 });
        let preview = engine.apply(Command::PreviewPlacement { def_id: "hut".into(), x: 0, y: 0 });
        let Event::PlacementPreview { cells, .. } = &preview[0] else {
            panic!("expected preview");
        };
        assert!(!cells.iter().find(|cell| cell.x == 1 && cell.y == 1).unwrap().valid);
        assert!(cells.iter().find(|cell| cell.x == 0 && cell.y == 0).unwrap().valid);
        engine.apply(Command::RemoveBuilding { uid: 0 });
        assert!(engine.snapshot().objects.is_empty());
        let placed = engine.apply(Command::PlaceBuilding { def_id: "hut".into(), x: 1, y: 1 });
        let Event::BuildingPlaced { uid, .. } = placed[0] else {
            panic!("expected placed");
        };
        assert!(engine.buildings.mark_damaged(uid));
        let repaired = engine.apply(Command::RepairBuilding { uid });
        assert!(matches!(repaired[0], Event::RepairStarted { .. }));
        engine.apply(Command::Advance { ms: 1 });
        assert!(!engine.snapshot().objects.iter().find(|object| object.uid == uid).unwrap().damaged);
    }

    #[test]
    fn real_building_can_upgrade_levels() {        let base = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../../android-native/app/src/main/assets/game-data");
        let catalog = Catalog::from_json(&std::fs::read_to_string(base.join("buildings.json")).unwrap()).unwrap();
        let mut engine = Engine::new(catalog, Bounds::new(200, 200), MissionBook::default(), TutorialState::default());
        engine.expansions = (0..196).collect();
        engine.wallet.add(Resource::Coins, 1_000_000).unwrap();
        engine.wallet.add(Resource::Wood, 1_000_000).unwrap();
        engine.apply(Command::PlaceBuilding { def_id: "Barracks 01".into(), x: 0, y: 0 });
        for _ in 0..3 {
            engine.buildings.advance_step(0, &engine.catalog).ok();
        }
        engine.apply(Command::Advance { ms: 60_000 });
        let started = engine.apply(Command::UpgradeBuilding { uid: 0 });
        assert!(matches!(started[0], Event::UpgradeStarted { level: 2, .. }));
        engine.apply(Command::Advance { ms: 30_000 });
        assert_eq!(engine.snapshot().objects[0].level, 2);
        let second = engine.apply(Command::UpgradeBuilding { uid: 0 });
        assert!(matches!(second[0], Event::UpgradeStarted { level: 3, .. }));
        engine.apply(Command::Advance { ms: 60_000 });
        assert_eq!(engine.snapshot().objects[0].level, 3);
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
        let mut engine = Engine::new(catalog(), Bounds::new(16, 16), MissionBook::default(), TutorialState::default());
        engine.expansions = (0..196).collect();
        let raw = r#"{"objects":[{"id":1,"itemName":"hut","position":"1,1,0"},{"id":2,"itemName":"rock","position":"5,5,0"}]}"#;
        assert_eq!(engine.seed_island(raw).unwrap(), 2);
        assert_eq!(engine.snapshot().objects.len(), 2);
    }

    #[test]
    fn xp_levels_up_with_historical_curve() {
        let mut engine = engine();
        engine.set_level_curve(vec![0, 7, 20]);
        assert_eq!(engine.level, 1);
        engine.add_xp(7);
        assert_eq!(engine.level, 2);
        engine.add_xp(13);
        assert_eq!(engine.level, 3);
        assert_eq!(engine.xp, 20);
    }

    #[test]
    fn real_game_data_loads() {        let base = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../../android-native/app/src/main/assets/game-data");
        let buildings = std::fs::read_to_string(base.join("buildings.json")).unwrap();
        let missions = std::fs::read_to_string(base.join("missions.json")).unwrap();
        let tutorial = std::fs::read_to_string(base.join("tutorial.json")).unwrap();
        let catalog = Catalog::from_json(&buildings).unwrap();
        assert!(catalog.len() >= 115);
        assert!(catalog.get("Barracks 01").is_some());
        let book = MissionBook::from_json(&missions).unwrap();
        assert_eq!(book.missions.len(), 863);
        let steps: Vec<TutorialStepDef> = serde_json::from_str(&tutorial).unwrap();
        assert_eq!(steps.len(), 100);
    }
}
