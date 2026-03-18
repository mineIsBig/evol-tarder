#!/usr/bin/env python3
"""Model registry for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path
import json

from src.common.log_config import get_logger
from src.storage.session import get_session
from src.storage.models import ModelRegistry as ModelRegistryDB

logger = get_logger(__name__)


class ModelRegistry:
    """Model registry for managing trained models."""
    
    def __init__(self, models_dir: str = "models"):
        self.models_dir = Path(models_dir)
        self.models_dir.mkdir(parents=True, exist_ok=True)
    
    def register_model(self, model_name: str, model_type: str, horizon: int,
                      model_path: str, feature_names: List[str],
                      hyperparameters: Dict[str, Any],
                      metrics: Optional[Dict[str, float]] = None) -> int:
        """Register a new model in the registry."""
        version = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        with get_session() as session:
            model = ModelRegistryDB(
                model_name=model_name,
                model_type=model_type,
                horizon=horizon,
                version=version,
                model_path=model_path,
                feature_names=feature_names,
                hyperparameters=hyperparameters,
                metrics=metrics,
                is_active=False
            )
            session.add(model)
            session.flush()
            model_id = model.id
        
        logger.info(f"Model registered: {model_name} v{version} (ID: {model_id})")
        return model_id
    
    def activate_model(self, model_id: int) -> None:
        """Activate a model (deactivate others for same horizon)."""
        with get_session() as session:
            # Get model info
            model = session.query(ModelRegistryDB).filter_by(id=model_id).first()
            if not model:
                raise ValueError(f"Model {model_id} not found")
            
            # Deactivate all models for this horizon
            session.query(ModelRegistryDB).filter_by(
                horizon=model.horizon
            ).update({"is_active": False})
            
            # Activate this model
            model.is_active = True
        
        logger.info(f"Model {model_id} activated")
    
    def get_active_model(self, horizon: int) -> Optional[Dict[str, Any]]:
        """Get the active model for a specific horizon."""
        with get_session() as session:
            model = session.query(ModelRegistryDB).filter_by(
                horizon=horizon,
                is_active=True
            ).first()
            
            if not model:
                return None
            
            return {
                "id": model.id,
                "model_name": model.model_name,
                "model_type": model.model_type,
                "horizon": model.horizon,
                "version": model.version,
                "model_path": model.model_path,
                "feature_names": model.feature_names,
                "hyperparameters": model.hyperparameters,
                "metrics": model.metrics
            }
    
    def list_models(self, horizon: Optional[int] = None) -> List[Dict[str, Any]]:
        """List all models, optionally filtered by horizon."""
        with get_session() as session:
            query = session.query(ModelRegistryDB)
            
            if horizon is not None:
                query = query.filter_by(horizon=horizon)
            
            models = query.all()
            
            return [
                {
                    "id": m.id,
                    "model_name": m.model_name,
                    "model_type": m.model_type,
                    "horizon": m.horizon,
                    "version": m.version,
                    "is_active": m.is_active,
                    "metrics": m.metrics,
                    "created_at": m.created_at.isoformat() if m.created_at else None
                }
                for m in models
            ]
    
    def get_model_path(self, model_name: str, horizon: int, version: str) -> Path:
        """Get the path for saving a model."""
        return self.models_dir / f"{model_name}_h{horizon}_{version}.pkl"
    
    def delete_model(self, model_id: int) -> None:
        """Delete a model from the registry."""
        with get_session() as session:
            model = session.query(ModelRegistryDB).filter_by(id=model_id).first()
            if model:
                # Delete model file
                model_path = Path(model.model_path)
                if model_path.exists():
                    model_path.unlink()
                
                # Delete from database
                session.delete(model)
        
        logger.info(f"Model {model_id} deleted")


# Global registry instance
_registry = None


def get_model_registry() -> ModelRegistry:
    """Get global model registry instance."""
    global _registry
    if _registry is None:
        _registry = ModelRegistry()
    return _registry
