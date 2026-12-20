use serde::{Deserialize, Serialize};

pub const SUPPORTED_WAITS: [&str; 14] = [
    "object_placed",
    "object_placed_client",
    "object_selected",
    "object_built",
    "build_complete",
    "market_buy_click",
    "store_opened",
    "task_click",
    "quest_completion",
    "inventory_click",
    "speech_popup_continue",
    "episode_continue",
    "contract_screen_loaded",
    "contract_market_buy_click",
];

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct TutorialFunc {
    #[serde(default)]
    pub name: String,
    #[serde(default)]
    pub param: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct TutorialStepDef {
    #[serde(default)]
    pub id: String,
    #[serde(default)]
    pub text: String,
    #[serde(default)]
    pub validate_placement: Option<String>,
    #[serde(default)]
    pub combat_step: bool,
    #[serde(default)]
    pub funcs: Vec<TutorialFunc>,
}

impl TutorialStepDef {
    pub fn waits(&self) -> Vec<&TutorialFunc> {
        self.funcs.iter().filter(|func| is_wait(&func.name)).collect()
    }

    pub fn supported_waits(&self) -> Vec<&TutorialFunc> {
        self.waits().into_iter().filter(|func| SUPPORTED_WAITS.contains(&event_name(&func.name).as_str())).collect()
    }

    pub fn has_func(&self, name: &str) -> bool {
        self.funcs.iter().any(|func| func.name == name)
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct TutorialTransition {
    pub advanced: bool,
    pub index: usize,
    pub step_id: String,
    pub paused: Option<String>,
    pub completed: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct TutorialSnapshot {
    pub index: usize,
    pub step_id: String,
    pub text: String,
    pub active: bool,
    pub completed: bool,
    pub skipped: bool,
    pub paused_reason: Option<String>,
    pub waiting: Vec<String>,
    pub highlights: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct TutorialState {
    pub steps: Vec<TutorialStepDef>,
    pub index: usize,
    pub active: bool,
    pub completed: bool,
    pub skipped: bool,
    pub paused_reason: Option<String>,
}

fn camel_to_snake(value: &str) -> String {
    let mut result = String::new();
    for (position, character) in value.chars().enumerate() {
        if character.is_uppercase() {
            if position > 0 {
                result.push('_');
            }
            result.extend(character.to_lowercase());
        } else {
            result.push(character);
        }
    }
    result
}

pub fn event_name(func: &str) -> String {
    let trimmed = func.strip_prefix("waitFor").or_else(|| func.strip_prefix("waitfor")).unwrap_or(func);
    camel_to_snake(trimmed)
}

fn is_wait(name: &str) -> bool {
    name.starts_with("waitFor") || name.starts_with("waitfor")
}

impl TutorialState {
    pub fn new(steps: Vec<TutorialStepDef>) -> Self {
        let active = !steps.is_empty();
        let mut state = Self { steps, index: 0, active, completed: false, skipped: false, paused_reason: None };
        state.settle();
        state
    }

    pub fn current(&self) -> Option<&TutorialStepDef> {
        self.steps.get(self.index)
    }

    fn settle(&mut self) {
        let mut guard = 0;
        while guard <= self.steps.len() {
            guard += 1;
            let Some(step) = self.steps.get(self.index) else {
                self.completed = true;
                self.active = false;
                return;
            };
            if step.has_func("progressStep") {
                self.index += 1;
                continue;
            }
            if step.has_func("pauseTutorial") {
                self.active = false;
                return;
            }
            let waits = step.waits();
            if step.combat_step || (!waits.is_empty() && step.supported_waits().is_empty()) {
                self.paused_reason = Some(format!("paso {} requiere sistemas no disponibles: {}", step.id, waits.iter().map(|func| func.name.clone()).collect::<Vec<_>>().join(", ")));
                self.active = false;
            }
            return;
        }
    }

    pub fn on_event(&mut self, event: &str, param: &str) -> TutorialTransition {
        let before = self.index;
        if self.active && !self.completed && !self.skipped {
            if let Some(step) = self.steps.get(self.index) {
                let matched = step.supported_waits().into_iter().any(|func| {
                    event_name(&func.name) == event && (func.param.is_empty() || param.is_empty() || func.param == param)
                });
                if matched {
                    self.index += 1;
                    self.paused_reason = None;
                    self.settle();
                }
            }
        }
        let step = self.steps.get(self.index);
        TutorialTransition {
            advanced: self.index != before,
            index: self.index,
            step_id: step.map(|entry| entry.id.clone()).unwrap_or_default(),
            paused: self.paused_reason.clone(),
            completed: self.completed,
        }
    }

    pub fn skip(&mut self) {
        self.skipped = true;
        self.active = false;
    }

    pub fn pending_quest(&self) -> Option<String> {
        let step = self.steps.get(self.index)?;
        step.supported_waits()
            .into_iter()
            .find(|func| event_name(&func.name) == "quest_completion" && !func.param.is_empty())
            .map(|func| func.param.clone())
    }

    pub fn snapshot(&self) -> TutorialSnapshot {
        let step = self.steps.get(self.index);
        TutorialSnapshot {
            index: self.index,
            step_id: step.map(|entry| entry.id.clone()).unwrap_or_default(),
            text: step.map(|entry| entry.text.clone()).unwrap_or_default(),
            active: self.active,
            completed: self.completed,
            skipped: self.skipped,
            paused_reason: self.paused_reason.clone(),
            waiting: step.map(|entry| entry.waits().iter().map(|func| event_name(&func.name)).collect()).unwrap_or_default(),
            highlights: step
                .map(|entry| {
                    entry
                        .funcs
                        .iter()
                        .filter(|func| matches!(func.name.as_str(), "arrowTarget" | "arrowAttach" | "stencilUIItem" | "attachStencil" | "arrowIsland"))
                        .map(|func| func.param.clone())
                        .collect()
                })
                .unwrap_or_default(),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn steps() -> Vec<TutorialStepDef> {
        vec![
            TutorialStepDef { id: "start".into(), funcs: vec![TutorialFunc { name: "waitForObjectPlaced".into(), param: "Z11".into() }], ..Default::default() },
            TutorialStepDef { id: "select".into(), funcs: vec![TutorialFunc { name: "waitForObjectSelected".into(), param: "Z11".into() }], ..Default::default() },
            TutorialStepDef { id: "combat".into(), combat_step: true, funcs: vec![TutorialFunc { name: "waitForBattleStart".into(), param: "".into() }], ..Default::default() },
        ]
    }

    #[test]
    fn advances_on_matching_event() {
        let mut state = TutorialState::new(steps());
        assert_eq!(state.index, 0);
        let transition = state.on_event("object_placed", "Z11");
        assert!(transition.advanced);
        assert_eq!(state.index, 1);
        assert!(!state.on_event("object_selected", "OTHER").advanced);
        assert!(state.on_event("object_selected", "Z11").advanced);
    }

    #[test]
    fn pauses_at_combat() {
        let mut state = TutorialState::new(steps());
        state.on_event("object_placed", "Z11");
        state.on_event("object_selected", "Z11");
        assert!(!state.active);
        assert!(state.paused_reason.is_some());
    }

    #[test]
    fn persists_position() {
        let mut state = TutorialState::new(steps());
        state.on_event("object_placed", "Z11");
        let raw = serde_json::to_string(&state).unwrap();
        let loaded: TutorialState = serde_json::from_str(&raw).unwrap();
        assert_eq!(loaded.index, 1);
    }
}
