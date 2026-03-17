"""Model registry for BTC Alpha Engine."""

import json
from typing import Dict, Any, Optional, List
import pandas as pd
from datetime import datetime

from .base_model import BaseModel
from ..storage.models import ModelRegistry as DBModelRegistry
from ..storage.session import get_session
from ..common.logging import get_logger


class ModelRegistry:
    """Manage model registration and persistence."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
        self.registered_models: Dict[str, BaseModel] = {}
    
    def register_model(self, model: BaseModel) -> None:
        """Register a trained model."""
        self.registered_models[model.model_id] = model
        self.logger.info(f"Registered model {model.model_id}")
    
    def get_model(self, model_id: str) -> Optional[BaseModel]:
        """Get a registered model."""
        return self.registered_models.get(model_id)
    
    def list_models(self) -> List[str]:
        """List all registered models."""
        return list(self.registered_models.keys())
    
    def save_model_to_db(self, model: BaseModel) -> None:
        """Save model metadata to database."""
        metadata = model.get_metadata()
        
        # Serialize complex objects
        features_json = json.dumps(metadata.get("feature_names", []))
        params_json = json.dumps(metadata.get("params", {}))
        
        db_model = DBModelRegistry(
            model_id=model.model_id,
            model_type=type(model).__name__,
            horizon=model.horizon,
            features=features_json,
            parameters=params_json,
            training_date=metadata.get("training_date", datetime.now()),
            is_active=True,
        )
        
        with get_session() as session:
            # Check if model already exists
            existing = session.query(DBModelRegistry).filter(
                DBModelRegistry.model_id == model.model_id
            ).first()
            
            if existing:
                # Update existing model
                existing.model_type = db_model.model_type
                existing.horizon = db_model.horizon
                existing.features = db_model.features
                existing.parameters = db_model.parameters
                existing.training_date = db_model.training_date
                existing.last_updated = datetime.now()
                existing.is_active = db_model.is_active
            else:
                # Add new model
                session.add(db_model)
            
            session.commit()
        
        self.logger.info(f"Saved model {model.model_id} to database")
    
    def load_model_from_db(self, model_id: str) -> Optional[Dict[str, Any]]:
        """Load model metadata from database."""
        with get_session() as session:
            db_model = session.query(DBModelRegistry).filter(
                DBModelRegistry.model_id == model_id
            ).first()
            
            if not db_model:
                return None
            
            # Deserialize JSON fields
            features = json.loads(db_model.features) if db_model.features else []
            params = json.loads(db_model.parameters) if db_model.parameters else {}
            
            return {
                "model_id": db_model.model_id,
                "model_type": db_model.model_type,
                "horizon": db_model.horizon,
                "features": features,
                "params": params,
                "training_date": db_model.training_date,
                "is_active": db_model.is_active,
            }
    
    def get_active_models(self) -> List[Dict[str, Any]]:
        """Get all active models from database."""
        with get_session() as session:
            db_models = session.query(DBModelRegistry).filter(
                DBModelRegistry.is_active == True
            ).all()
            
            models = []
            for db_model in db_models:
                features = json.loads(db_model.features) if db_model.features else []
                params = json.loads(db_model.parameters) if db_model.parameters else {}
                
                models.append({
                    "model_id": db_model.model_id,
                    "model_type": db_model.model_type,
                    "horizon": db_model.horizon,
                    "features": features,
                    "params": params,
                    "training_date": db_model.training_date,
                    "is_active": db_model.is_active,
                })
            
            return models
