"""Model registry for BTC Alpha Engine.

Manages model versioning, storage, and retrieval.
"""
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime
from pathlib import Path
import json
import hashlib

from src.common.config import get_settings
from src.common.logging import get_logger
from src.models.base_model import BaseModel

logger = get_logger(__name__)


class ModelRegistry:
    """Registry for managing trained models."""
    
    def __init__(self, registry_path: Optional[str] = None):
        settings = get_settings()
        self.registry_path = Path(registry_path or "models")
        self.registry_path.mkdir(parents=True, exist_ok=True)
        
        self._models: Dict[str, BaseModel] = {}
        self._metadata: Dict[str, Dict] = {}
    
    def _generate_version(self, model_name: str, horizon: int) -> str:
        """Generate version string for model.
        
        Args:
            model_name: Name of the model
            horizon: Prediction horizon
            
        Returns:
            Version string
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{model_name}_h{horizon}_{timestamp}"
    
    def register_model(self, model: BaseModel, 
                       metrics: Optional[Dict[str, float]] = None) -> str:
        """Register a trained model in the registry.
        
        Args:
            model: Trained model to register
            metrics: Optional performance metrics
            
        Returns:
            Model version ID
        """
        version = self._generate_version(model.model_name, model.horizon)
        
        # Save model to disk
        model_path = self.registry_path / f"{version}.pkl"
        model.save(str(model_path))
        
        # Store metadata
        metadata = {
            "version": version,
            "model_name": model.model_name,
            "horizon": model.horizon,
            "feature_names": model.feature_names,
            "hyperparameters": model.hyperparameters,
            "metrics": metrics or model.metrics,
            "created_at": datetime.now().isoformat(),
            "model_path": str(model_path)
        }
        
        self._metadata[version] = metadata
        self._save_metadata()
        
        logger.info(f"Registered model {version} to registry")
        return version
    
    def load_model(self, version: str) -> BaseModel:
        """Load a model from the registry.
        
        Args:
            version: Model version ID
            
        Returns:
            Loaded model
        """
        if version not in self._metadata:
            raise ValueError(f"Model version {version} not found in registry")
        
        metadata = self._metadata[version]
        model_path = metadata["model_path"]
        
        # Import appropriate model class
        model_name = metadata["model_name"]
        
        if model_name == "logistic_regression":
            from src.models.sklearn_models import LogisticRegressionModel
            model = LogisticRegressionModel(metadata["horizon"])
        elif model_name == "random_forest":
            from src.models.sklearn_models import RandomForestModel
            model = RandomForestModel(metadata["horizon"])
        elif model_name == "lightgbm":
            from src.models.lightgbm_models import LightGBMModel
            model = LightGBMModel(metadata["horizon"])
        else:
            raise ValueError(f"Unknown model type: {model_name}")
        
        model.load(model_path)
        return model
    
    def get_active_model(self, model_name: str, horizon: int) -> Optional[BaseModel]:
        """Get the currently active model for a given name and horizon.
        
        Args:
            model_name: Name of the model
            horizon: Prediction horizon
            
        Returns:
            Active model or None if not found
        """
        # Find the most recent model
        matching_models = [
            v for v, m in self._metadata.items()
            if m["model_name"] == model_name and m["horizon"] == horizon
        ]
        
        if not matching_models:
            return None
        
        # Sort by creation time (newest first)
        latest_version = sorted(matching_models, reverse=True)[0]
        return self.load_model(latest_version)
    
    def list_models(self, model_name: Optional[str] = None, 
                    horizon: Optional[int] = None) -> List[Dict]:
        """List all models in the registry.
        
        Args:
            model_name: Optional filter by model name
            horizon: Optional filter by horizon
            
        Returns:
            List of model metadata
        """
        models = []
        
        for version, metadata in self._metadata.items():
            if model_name and metadata["model_name"] != model_name:
                continue
            if horizon and metadata["horizon"] != horizon:
                continue
            models.append(metadata)
        
        # Sort by creation time (newest first)
        models.sort(key=lambda x: x["created_at"], reverse=True)
        return models
    
    def get_best_model(self, model_name: str, horizon: int, 
                       metric: str = "sharpe") -> Optional[Dict]:
        """Get the best performing model based on a metric.
        
        Args:
            model_name: Name of the model
            horizon: Prediction horizon
            metric: Metric to optimize
            
        Returns:
            Best model metadata or None
        """
        models = self.list_models(model_name, horizon)
        
        if not models:
            return None
        
        # Filter models with the metric
        models_with_metric = [
            m for m in models 
            if m.get("metrics") and metric in m["metrics"]
        ]
        
        if not models_with_metric:
            return models[0]  # Return most recent
        
        # Sort by metric (higher is better)
        best = max(models_with_metric, key=lambda x: x["metrics"][metric])
        return best
    
    def delete_model(self, version: str) -> None:
        """Delete a model from the registry.
        
        Args:
            version: Model version ID
        """
        if version not in self._metadata:
            raise ValueError(f"Model version {version} not found in registry")
        
        metadata = self._metadata[version]
        model_path = Path(metadata["model_path"])
        
        if model_path.exists():
            model_path.unlink()
        
        del self._metadata[version]
        self._save_metadata()
        
        logger.info(f"Deleted model {version} from registry")
    
    def _save_metadata(self) -> None:
        """Save registry metadata to disk."""
        metadata_path = self.registry_path / "registry.json"
        with open(metadata_path, "w") as f:
            json.dump(self._metadata, f, indent=2, default=str)
    
    def _load_metadata(self) -> None:
        """Load registry metadata from disk."""
        metadata_path = self.registry_path / "registry.json"
        if metadata_path.exists():
            with open(metadata_path, "r") as f:
                self._metadata = json.load(f)


# Global registry instance
_registry: Optional[ModelRegistry] = None


def get_model_registry(registry_path: Optional[str] = None) -> ModelRegistry:
    """Get or create the global model registry.
    
    Args:
        registry_path: Optional path to registry
        
    Returns:
        ModelRegistry instance
    """
    global _registry
    if _registry is None:
        _registry = ModelRegistry(registry_path)
        _registry._load_metadata()
    return _registry