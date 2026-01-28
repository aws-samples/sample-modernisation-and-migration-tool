"""
Configuration class for the ADOSEA stack
"""

from typing import Any, Dict, Optional


class AppConfig:
    def __init__(self, config: Dict[str, Any], stack_name: str):
        self.stack_name = stack_name
        self.config = config
        self.existing_role_arn: Optional[str] = config.get("existing_role_arn")
        
    @property
    def deploy_ui(self) -> bool:
        return self.config.get("ui", {}).get("deploy_ui", True)
        
    @property
    def open_to_public_internet(self) -> bool:
        return self.config.get("ui", {}).get("open_to_public_internet", True)