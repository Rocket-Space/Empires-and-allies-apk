use empires_economy::{Resource, Wallet};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};
use thiserror::Error;

pub const SUPPORTED_ACTIONS: [&str; 8] = [
    "place",
    "build",
    "harvest",
    "resourceAdded",
    "inventoryAdded",
    "spend",
    "finishBuilding",
    "autoComplete",
];

pub const STATE_ACTIONS: [&str; 4] = ["inventoryCount", "countPlaced", "countState", "countPlacements"];

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct RequirementDef {
    #[serde(default)]
    pub kind: String,
    #[serde(default)]
    pub count: i64,
    #[serde(default)]
    pub quest_tree: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct TaskDef {
    #[serde(default)]
    pub id: String,
    #[serde(default)]
    pub action: String,
    #[serde(default = "one")]
    pub required: i64,
    #[serde(default)]
    pub description: String,
    #[serde(default)]
    pub icon: String,
    #[serde(default)]
    pub targets: BTreeMap<String, String>,
}

fn one() -> i64 {
    1
}

impl TaskDef {
    pub fn target_values(&self) -> Vec<String> {
        self.targets
            .values()
            .flat_map(|value| value.split(','))
            .map(|value| value.trim().to_string())
            .filter(|value| !value.is_empty())
            .collect()
    }

    pub fn supported(&self) -> bool {
        SUPPORTED_ACTIONS.contains(&self.action.as_str()) || STATE_ACTIONS.contains(&self.action.as_str())
    }

    pub fn state_supported(&self) -> bool {
        STATE_ACTIONS.contains(&self.action.as_str())
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct RewardDef {
    #[serde(default)]
    pub kind: String,
    #[serde(default)]
    pub count: i64,
    #[serde(default)]
    pub item: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct MissionDef {
    #[serde(default)]
    pub id: String,
    #[serde(default)]
    pub title: String,
    #[serde(default)]
    pub description: String,
    #[serde(default)]
    pub hint: String,
    #[serde(default)]
    pub complete: String,
    #[serde(default)]
    pub visible: bool,
    #[serde(default)]
    pub forced: bool,
    #[serde(default)]
    pub intro_icon: String,
    #[serde(default)]
    pub requirements: Vec<RequirementDef>,
    #[serde(default)]
    pub sequels: Vec<String>,
    #[serde(default)]
    pub tasks: Vec<TaskDef>,
    #[serde(default)]
    pub rewards: Vec<RewardDef>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum MissionStatus {
    Locked,
    Available,
    Active,
    Completed,
    Claimed,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct ObjectiveState {
    pub progress: i64,
    pub completed: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MissionState {
    pub status: MissionStatus,
    pub objectives: Vec<ObjectiveState>,
    pub claimed: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct MissionEvent {
    pub action: String,
    pub targets: Vec<String>,
    pub amount: i64,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct PlacedObject {
    pub id: String,
    pub code: String,
    pub state: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct MissionContext {
    pub inventory: BTreeMap<String, i64>,
    pub placed: Vec<PlacedObject>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MissionChange {
    pub mission_id: String,
    pub status: MissionStatus,
    pub completed_task: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MissionSnapshot {
    pub id: String,
    pub title: String,
    pub status: MissionStatus,
    pub tasks: Vec<TaskSnapshot>,
    pub rewards: Vec<RewardDef>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct TaskSnapshot {
    pub id: String,
    pub action: String,
    pub description: String,
    pub progress: i64,
    pub required: i64,
    pub completed: bool,
    pub supported: bool,
}

#[derive(Debug, Error)]
pub enum MissionError {
    #[error("unknown mission {0}")]
    Unknown(String),
    #[error("mission {0} is not completed")]
    NotCompleted(String),
    #[error("mission {0} was already claimed")]
    AlreadyClaimed(String),
}

fn target_matches(values: &[String], targets: &[String]) -> bool {
    targets.is_empty() || values.iter().any(|value| targets.iter().any(|target| value.eq_ignore_ascii_case(target)))
}

fn count_for_task(task: &TaskDef, context: &MissionContext) -> Option<i64> {
    let targets = task.target_values();
    match task.action.as_str() {
        "inventoryCount" => {
            if targets.is_empty() {
                Some(context.inventory.values().copied().sum())
            } else {
                Some(targets.iter().map(|target| *context.inventory.get(target).unwrap_or(&0)).max().unwrap_or(0))
            }
        }
        "countPlaced" | "countPlacements" => Some(
            context
                .placed
                .iter()
                .filter(|object| target_matches(&[object.id.clone(), object.code.clone()], &targets))
                .count() as i64,
        ),
        "countState" => {
            let state_filter = task.targets.get("state").map(|state| state.to_lowercase());
            Some(
                context
                    .placed
                    .iter()
                    .filter(|object| target_matches(&[object.id.clone(), object.code.clone()], &targets))
                    .filter(|object| state_filter.as_ref().map(|state| object.state.to_lowercase() == *state).unwrap_or(true))
                    .count() as i64,
            )
        }
        _ => None,
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct MissionBook {
    pub missions: BTreeMap<String, MissionDef>,
    pub states: BTreeMap<String, MissionState>,
}

impl MissionBook {
    pub fn from_json(raw: &str) -> Result<Self, serde_json::Error> {
        let definitions: Vec<MissionDef> = serde_json::from_str(raw)?;
        Ok(Self::new(definitions))
    }

    pub fn new(definitions: Vec<MissionDef>) -> Self {
        let missions: BTreeMap<String, MissionDef> = definitions.into_iter().map(|mission| (mission.id.clone(), mission)).collect();
        let states = missions
            .keys()
            .map(|id| (id.clone(), MissionState { status: MissionStatus::Locked, objectives: Vec::new(), claimed: false }))
            .collect();
        let mut book = Self { missions, states };
        book.reset_objectives();
        book
    }

    fn reset_objectives(&mut self) {
        for (id, mission) in &self.missions {
            let state = self.states.entry(id.clone()).or_insert(MissionState { status: MissionStatus::Locked, objectives: Vec::new(), claimed: false });
            if state.objectives.is_empty() {
                state.objectives = mission.tasks.iter().map(|_| ObjectiveState::default()).collect();
            }
        }
    }

    pub fn refresh(&mut self, level: i64, completed_trees: &BTreeSet<String>) {
        for (id, mission) in &self.missions {
            let state = self.states.get_mut(id).expect("mission state exists");
            if state.status != MissionStatus::Locked {
                continue;
            }
            let mut allowed = true;
            for requirement in &mission.requirements {
                match requirement.kind.as_str() {
                    "level" => allowed &= level >= requirement.count,
                    "questTree" => allowed &= completed_trees.contains(&requirement.quest_tree),
                    "built" => allowed = false,
                    _ => allowed = false,
                }
            }
            if allowed {
                state.status = MissionStatus::Available;
            }
        }
    }

    pub fn activate(&mut self, id: &str) -> bool {
        let Some(mission) = self.missions.get(id) else {
            return false;
        };
        let Some(state) = self.states.get_mut(id) else {
            return false;
        };
        if state.status != MissionStatus::Available {
            return false;
        }
        state.status = MissionStatus::Active;
        for (position, task) in mission.tasks.iter().enumerate() {
            if task.action == "autoComplete" {
                state.objectives[position].progress = task.required;
                state.objectives[position].completed = true;
            }
        }
        true
    }

    pub fn ensure_active(&mut self, id: &str) -> bool {
        match self.states.get(id).map(|state| state.status) {
            Some(MissionStatus::Available) => self.activate(id),
            Some(MissionStatus::Active) => true,
            _ => false,
        }
    }

    pub fn activate_available(&mut self, limit: usize) -> usize {
        let active = self.states.values().filter(|state| state.status == MissionStatus::Active).count();
        let remaining = limit.saturating_sub(active);
        if remaining == 0 {
            return 0;
        }
        let available: Vec<String> = self
            .states
            .iter()
            .filter(|(_, state)| state.status == MissionStatus::Available)
            .map(|(id, _)| id.clone())
            .take(remaining)
            .collect();
        let mut count = 0;
        for id in available {
            if self.activate(&id) {
                count += 1;
            }
        }
        count
    }

    pub fn apply_event(&mut self, event: &MissionEvent) -> Vec<MissionChange> {
        let mut changes = Vec::new();
        let ids: Vec<String> = self.states.keys().cloned().collect();
        for id in ids {
            let Some(mission) = self.missions.get(&id) else {
                continue;
            };
            let Some(state) = self.states.get_mut(&id) else {
                continue;
            };
            if state.status != MissionStatus::Active {
                continue;
            }
            let mut changed = false;
            let mut completed_task = None;
            let mut completed_mission = false;
            for (position, task) in mission.tasks.iter().enumerate() {
                let objective = &mut state.objectives[position];
                if objective.completed || !task.supported() || task.action != event.action {
                    continue;
                }
                let targets = task.target_values();
                let matches = targets.is_empty() || targets.iter().any(|target| event.targets.iter().any(|value| value.eq_ignore_ascii_case(target)));
                if !matches {
                    continue;
                }
                objective.progress = (objective.progress + event.amount.max(0)).min(task.required);
                changed = true;
                if objective.progress >= task.required {
                    objective.completed = true;
                    completed_task = Some(task.id.clone());
                }
            }
            if changed {
                if state.objectives.iter().all(|objective| objective.completed) {
                    state.status = MissionStatus::Completed;
                    completed_mission = true;
                }
                changes.push(MissionChange { mission_id: id.clone(), status: state.status, completed_task });
            }
            if completed_mission {
                let sequels = self.missions.get(&id).map(|mission| mission.sequels.clone()).unwrap_or_default();
                for sequel in sequels {
                    if let Some(next) = self.states.get_mut(&sequel) {
                        if next.status == MissionStatus::Locked {
                            next.status = MissionStatus::Available;
                        }
                    }
                }
            }
        }
        changes
    }

    pub fn reconcile(&mut self, context: &MissionContext) -> Vec<MissionChange> {
        let mut changes = Vec::new();
        let ids: Vec<String> = self.states.keys().cloned().collect();
        let mut completed = Vec::new();
        for id in ids {
            let Some(mission) = self.missions.get(&id).cloned() else {
                continue;
            };
            let Some(state) = self.states.get_mut(&id) else {
                continue;
            };
            if state.status != MissionStatus::Active {
                continue;
            }
            let mut changed = false;
            let mut completed_task = None;
            for (position, task) in mission.tasks.iter().enumerate() {
                if state.objectives[position].completed || !task.state_supported() {
                    continue;
                }
                let Some(count) = count_for_task(task, context) else {
                    continue;
                };
                let capped = count.min(task.required);
                if capped != state.objectives[position].progress {
                    state.objectives[position].progress = capped;
                    changed = true;
                }
                if count >= task.required {
                    state.objectives[position].completed = true;
                    completed_task = Some(task.id.clone());
                }
            }
            if changed {
                if state.objectives.iter().all(|objective| objective.completed) {
                    state.status = MissionStatus::Completed;
                    completed.push(id.clone());
                }
                changes.push(MissionChange { mission_id: id, status: state.status, completed_task });
            }
        }
        for id in completed {
            let sequels = self.missions.get(&id).map(|mission| mission.sequels.clone()).unwrap_or_default();
            for sequel in sequels {
                if let Some(next) = self.states.get_mut(&sequel) {
                    if next.status == MissionStatus::Locked {
                        next.status = MissionStatus::Available;
                    }
                }
            }
        }
        changes
    }

    pub fn claim(&mut self, id: &str, wallet: &mut Wallet) -> Result<Vec<RewardDef>, MissionError> {        let mission = self.missions.get(id).cloned().ok_or_else(|| MissionError::Unknown(id.to_string()))?;
        let state = self.states.get_mut(id).ok_or_else(|| MissionError::Unknown(id.to_string()))?;
        if state.claimed {
            return Err(MissionError::AlreadyClaimed(id.to_string()));
        }
        if state.status != MissionStatus::Completed {
            return Err(MissionError::NotCompleted(id.to_string()));
        }
        for reward in &mission.rewards {
            if let Some(resource) = Resource::from_key(&reward.kind) {
                let _ = wallet.add(resource, reward.count.max(0));
            }
        }
        state.claimed = true;
        state.status = MissionStatus::Claimed;
        Ok(mission.rewards)
    }

    pub fn active_snapshots(&self) -> Vec<MissionSnapshot> {
        self.states
            .iter()
            .filter(|(_, state)| matches!(state.status, MissionStatus::Available | MissionStatus::Active | MissionStatus::Completed))
            .filter_map(|(id, state)| {
                let mission = self.missions.get(id)?;
                Some(MissionSnapshot {
                    id: id.clone(),
                    title: mission.title.clone(),
                    status: state.status,
                    tasks: mission
                        .tasks
                        .iter()
                        .enumerate()
                        .map(|(position, task)| TaskSnapshot {
                            id: task.id.clone(),
                            action: task.action.clone(),
                            description: task.description.clone(),
                            progress: state.objectives.get(position).map(|objective| objective.progress).unwrap_or(0),
                            required: task.required,
                            completed: state.objectives.get(position).map(|objective| objective.completed).unwrap_or(false),
                            supported: task.supported(),
                        })
                        .collect(),
                    rewards: mission.rewards.clone(),
                })
            })
            .collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn book() -> MissionBook {
        MissionBook::new(vec![MissionDef {
            id: "Q1".into(),
            title: "First".into(),
            tasks: vec![TaskDef { id: "Q1:0".into(), action: "place".into(), required: 2, targets: BTreeMap::from([("item".into(), "H16".into())]), ..Default::default() }],
            rewards: vec![RewardDef { kind: "coins".into(), count: 50, item: String::new() }],
            sequels: vec!["Q2".into()],
            ..Default::default()
        }, MissionDef { id: "Q2".into(), title: "Second".into(), ..Default::default() }])
    }

    #[test]
    fn progresses_and_completes() {
        let mut book = book();
        book.refresh(1, &BTreeSet::new());
        assert!(book.activate("Q1"));
        let event = MissionEvent { action: "place".into(), targets: vec!["H16".into()], amount: 1 };
        book.apply_event(&event);
        assert_eq!(book.states["Q1"].status, MissionStatus::Active);
        book.apply_event(&event);
        assert_eq!(book.states["Q1"].status, MissionStatus::Completed);
        assert_eq!(book.states["Q2"].status, MissionStatus::Available);
    }

    #[test]
    fn rewards_once() {
        let mut book = book();
        book.refresh(1, &BTreeSet::new());
        book.activate("Q1");
        let event = MissionEvent { action: "place".into(), targets: vec!["H16".into()], amount: 2 };
        book.apply_event(&event);
        let mut wallet = Wallet::default();
        let rewards = book.claim("Q1", &mut wallet).unwrap();
        assert_eq!(rewards.len(), 1);
        assert_eq!(wallet.get(Resource::Coins), 50);
        assert!(matches!(book.claim("Q1", &mut wallet), Err(MissionError::AlreadyClaimed(_))));
    }

    #[test]
    fn level_requirement() {
        let mut book = MissionBook::new(vec![MissionDef {
            id: "Q3".into(),
            requirements: vec![RequirementDef { kind: "level".into(), count: 5, quest_tree: String::new() }],
            ..Default::default()
        }]);
        book.refresh(4, &BTreeSet::new());
        assert_eq!(book.states["Q3"].status, MissionStatus::Locked);
        book.refresh(5, &BTreeSet::new());
        assert_eq!(book.states["Q3"].status, MissionStatus::Available);
    }

    #[test]
    fn reconciles_inventory_and_placed_state() {
        let mut book = MissionBook::new(vec![MissionDef {
            id: "Q4".into(),
            tasks: vec![
                TaskDef { id: "Q4:0".into(), action: "inventoryCount".into(), required: 2, targets: BTreeMap::from([("item".into(), "N43,N44".into())]), ..Default::default() },
                TaskDef { id: "Q4:1".into(), action: "countPlaced".into(), required: 2, targets: BTreeMap::from([("item".into(), "H16".into())]), ..Default::default() },
            ],
            ..Default::default()
        }]);
        book.refresh(1, &BTreeSet::new());
        book.activate("Q4");
        let mut context = MissionContext {
            inventory: BTreeMap::from([("N43".into(), 1), ("N44".into(), 1)]),
            placed: vec![PlacedObject { id: "H16".into(), code: "H16".into(), state: "Idle".into() }],
        };
        book.reconcile(&context);
        assert_eq!(book.states["Q4"].objectives[0].progress, 1);
        assert_eq!(book.states["Q4"].objectives[1].progress, 1);
        context.inventory.insert("N43".into(), 2);
        context.placed.push(PlacedObject { id: "H16".into(), code: "H16".into(), state: "Idle".into() });
        book.reconcile(&context);
        assert_eq!(book.states["Q4"].status, MissionStatus::Completed);
    }
}
