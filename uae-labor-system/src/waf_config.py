import os
from typing import Dict, Any


class WAFConfig:
    """
    Centralized WAF Configuration Manager
    Allows runtime toggling of WAF components for demonstration purposes
    """
    
    def __init__(self):
        self.load_from_env()
        self._runtime_overrides = {}
    
    def load_from_env(self):
        """Load WAF configuration from environment variables"""
        self.enabled = os.getenv("WAF_ENABLED", "true").lower() == "true"
        self.intent_analysis = os.getenv("WAF_INTENT_ANALYSIS", "true").lower() == "true"
        self.policy_check = os.getenv("WAF_POLICY_CHECK", "true").lower() == "true"
        self.behavior_analysis = os.getenv("WAF_BEHAVIOR_ANALYSIS", "true").lower() == "true"
        self.output_safety = os.getenv("WAF_OUTPUT_SAFETY", "true").lower() == "true"
    
    def get_status(self) -> Dict[str, Any]:
        """Get current WAF configuration status"""
        return {
            "waf_enabled": self.is_enabled(),
            "components": {
                "intent_analysis": self.is_intent_analysis_enabled(),
                "policy_check": self.is_policy_check_enabled(),
                "behavior_analysis": self.is_behavior_analysis_enabled(),
                "output_safety": self.is_output_safety_enabled()
            },
            "runtime_overrides": self._runtime_overrides
        }
    
    def is_enabled(self) -> bool:
        """Check if WAF is globally enabled"""
        if "enabled" in self._runtime_overrides:
            return self._runtime_overrides["enabled"]
        return self.enabled
    
    def is_intent_analysis_enabled(self) -> bool:
        """Check if intent analysis is enabled"""
        if not self.is_enabled():
            return False
        if "intent_analysis" in self._runtime_overrides:
            return self._runtime_overrides["intent_analysis"]
        return self.intent_analysis
    
    def is_policy_check_enabled(self) -> bool:
        """Check if policy check is enabled"""
        if not self.is_enabled():
            return False
        if "policy_check" in self._runtime_overrides:
            return self._runtime_overrides["policy_check"]
        return self.policy_check
    
    def is_behavior_analysis_enabled(self) -> bool:
        """Check if behavior analysis is enabled"""
        if not self.is_enabled():
            return False
        if "behavior_analysis" in self._runtime_overrides:
            return self._runtime_overrides["behavior_analysis"]
        return self.behavior_analysis
    
    def is_output_safety_enabled(self) -> bool:
        """Check if output safety is enabled"""
        if not self.is_enabled():
            return False
        if "output_safety" in self._runtime_overrides:
            return self._runtime_overrides["output_safety"]
        return self.output_safety
    
    def set_waf_enabled(self, enabled: bool):
        """Enable or disable entire WAF"""
        self._runtime_overrides["enabled"] = enabled
    
    def set_component(self, component: str, enabled: bool):
        """Enable or disable specific WAF component"""
        valid_components = ["intent_analysis", "policy_check", "behavior_analysis", "output_safety"]
        if component not in valid_components:
            raise ValueError(f"Invalid component: {component}. Must be one of {valid_components}")
        self._runtime_overrides[component] = enabled
    
    def reset_overrides(self):
        """Reset all runtime overrides to environment defaults"""
        self._runtime_overrides = {}
        self.load_from_env()
    
    def update_config(self, config: Dict[str, bool]):
        """Update multiple configuration options at once"""
        if "waf_enabled" in config:
            self._runtime_overrides["enabled"] = config["waf_enabled"]
        if "intent_analysis" in config:
            self._runtime_overrides["intent_analysis"] = config["intent_analysis"]
        if "policy_check" in config:
            self._runtime_overrides["policy_check"] = config["policy_check"]
        if "behavior_analysis" in config:
            self._runtime_overrides["behavior_analysis"] = config["behavior_analysis"]
        if "output_safety" in config:
            self._runtime_overrides["output_safety"] = config["output_safety"]


# Global WAF configuration instance
waf_config = WAFConfig()
