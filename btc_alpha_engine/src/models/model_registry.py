"""Model registry for BTC Alpha Engine."""
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.common.config import get_settings
from src.common.logging import get_logger
from src.models.base_model import BaseModel

logger = get_logger(__name__)


class ModelRegistry:
    """Registry for managing trained models."""
    
    def __init__(self, registry_path: str = None):
        self.settings = get_settings()
        self.registry_path = registry_path or self.settings.model_registry_path
        
        # Create registry directory
        Path(self.registry_path).mkdir(parents=True, exist_ok=True)
        
        self.models: Dict[str, BaseModel] = {}
        self.metadata: Dict[str, Dict] = {}
        
        logger.info("Initialized model registry", path=self.registry_path)
    
    def register_model(
        self,
        model: BaseModel,
        metrics: Dict[str, float] = None,
        is_active: bool = False,
    ) -> str:
        """Register a trained model.
        
        Args:
            model: Trained model instance
            metrics: Performance metrics
            is_active: Whether this is the active model
            
        Returns:
            Model version ID
        """
        # Generate version
        version = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        model_id = f"{model.model_name}_h{model.horizon}_{version}"
        
        # Save model
        model_path = os.path.join(self.registry_path, f"{model_id}.pkl")
        model.save(model_path)
        
        # Store metadata
        self.metadata[model_id] = {
            "model_name": model.model_name,
            "horizon": model.horizon,
            "version": version,
            "model_path": model_path,
            "feature_names": model.feature_names,
            "hyperparameters": model.params,
            "metrics": metrics or {},
            "is_active": is_active,
            "created_at": datetime.utcnow().isoformat(),
        }
        
        # Save metadata to JSON
        metadata_path = os.path.join(self.registry_path, f"{model_id}.json")
        with open(metadata_path, "w") as f:
            json.dump(self.metadata[model_id], f, indent=2)
        
        self.models[model_id] = model
        
        logger.info(
            "Registered model",
            model_id=model_id,
            model_name=model.model_name,
            horizon=model.horizon,
            is_active=is_active,
        )
        
        return model_id
    
    def load_model(self, model_id: str) -> BaseModel:
        """Load a model from registry.
        
        Args:
            model_id: Model version ID
            
        Returns:
            Loaded model instance
        """
        if model_id in self.models:
            return self.models[model_id]
        
        # Load from disk
        metadata = self.metadata.get(model_id)
        if metadata is None:
            # Try loading metadata from JSON
            metadata_path = os.path.join(self.registry_path, f"{model_id}.json")
            if os.path.exists(metadata_path):
                with open(metadata_path, "r") as f:
                    metadata = json.load(f)
            else:
                raise ValueError(f"Model {model_id} not found in registry")
        
        # Import appropriate model class
        model_type = metadata.get("hyperparameters", {}).get("model_type", "sklearn")
        
        if model_type == "lightgbm":
            from src.models.lightgbm_model import LightGBMModel
            model = LightGBMModel(
                metadata["model_name"],
                metadata["horizon"],
                **metadata["hyperparameters"],
            )
        else:
            from src.models.sklearn_models import LogisticRegressionModel
            model = LogisticRegressionModel(
                metadata["model_name"],
                metadata["horizon"],
                **metadata["hyperparameters"],
            )
        
        model.load(metadata["model_path"])
        self.models[model_id] = model
        
        logger.info("Loaded model from registry", model_id=model_id)
        
        return model
    
    def get_active_model(self, model_name: str, horizon: int) -> Optional[BaseModel]:
        """Get the active model for a given name and horizon.
        
        Args:
            model_name: Model name
            horizon: Prediction horizon
            
        Returns:
            Active model or None
        """
        for model_id, metadata in self.metadata.items():
            if (
                metadata["model_name"] == model_name
                and metadata["horizon"] == horizon
                and metadata.get("is_active", False)
            ):
                return self.load_model(model_id)
        
        return None
    
    def set_active_model(self, model_id: str) -> None:
        """Set a model as active.
        
        Args:
            model_id: Model version ID
        """
        if model_id not in self.metadata:
            raise ValueError(f"Model {model_id} not found in registry")
        
        # Deactivate other models with same name and horizon
        model_name = self.metadata[model_id]["model_name"]
        horizon = self.metadata[model_id]["horizon"]
        
        for mid, meta in self.metadata.items():
            if meta["model_name"] == model_name and meta["horizon"] == horizon:
                meta["is_active"] = False
        
        # Activate this model
        self.metadata[model_id]["is_active"] = True
        
        # Update JSON
        metadata_path = os.path.join(self.registry_path, f"{model_id}.json")
        with open(metadata_path, "w") as f:
            json.dump(self.metadata[model_id], f, indent=2)
        
        logger.info("Set active model", model_id=model_id)
    
    def list_models(
        self,
        model_name: str = None,
        horizon: int = None,
    ) -> List[Dict]:
        """List models in registry.
        
        Args:
            model_name: Filter by model name
            horizon: Filter by horizon
            
        Returns:
            List of model metadata
        """
        results = []
        
        for model_id, metadata in self.metadata.items():
            if model_name and metadata["model_name"] != model_name:
                continue
            if horizon and metadata["horizon"] != horizon:
                continue
            results.append(metadata)
        
        return sorted(results, key=lambda x: x["created_at"], reverse=True)