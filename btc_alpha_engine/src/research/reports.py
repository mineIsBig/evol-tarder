"""Report generation for BTC Alpha Engine."""
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.common.logging import get_logger

logger = get_logger(__name__)


class ReportGenerator:
    """Generate research and performance reports."""
    
    def __init__(self, output_dir: str = "reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_walk_forward_report(
        self,
        results: List[Dict],
        model_name: str,
        horizon: int,
    ) -> str:
        """Generate walk-forward validation report.
        
        Args:
            results: List of fold results
            model_name: Model name
            horizon: Prediction horizon
            
        Returns:
            Path to generated report
        """
        report = {
            "model_name": model_name,
            "horizon": horizon,
            "generated_at": datetime.utcnow().isoformat(),
            "n_folds": len(results),
            "folds": results,
        }
        
        # Calculate aggregate metrics
        if results:
            metrics_keys = results[0].get("metrics", {}).keys()
            aggregate = {}
            
            for key in metrics_keys:
                values = [r["metrics"][key] for r in results if key in r.get("metrics", {})]
                if values:
                    aggregate[f"{key}_mean"] = sum(values) / len(values)
                    aggregate[f"{key}_std"] = (sum((v - aggregate[f"{key}_mean"]) ** 2 for v in values) / len(values)) ** 0.5
            
            report["aggregate_metrics"] = aggregate
        
        # Save report
        report_path = self.output_dir / f"wf_report_{model_name}_h{horizon}.json"
        with open(report_path, "w") as f:
            json.dump(report, f, indent=2)
        
        logger.info("Generated walk-forward report", path=str(report_path))
        
        return str(report_path)
    
    def generate_model_comparison(
        self,
        models: List[Dict],
        output_name: str = "model_comparison",
    ) -> str:
        """Generate model comparison report.
        
        Args:
            models: List of model results
            output_name: Output file name
            
        Returns:
            Path to generated report
        """
        report = {
            "generated_at": datetime.utcnow().isoformat(),
            "n_models": len(models),
            "models": models,
        }
        
        # Save report
        report_path = self.output_dir / f"{output_name}.json"
        with open(report_path, "w") as f:
            json.dump(report, f, indent=2)
        
        logger.info("Generated model comparison report", path=str(report_path))
        
        return str(report_path)
    
    def generate_live_performance_report(
        self,
        metrics: Dict[str, Any],
        period: str = "daily",
    ) -> str:
        """Generate live trading performance report.
        
        Args:
            metrics: Performance metrics
            period: Report period (daily, weekly, monthly)
            
        Returns:
            Path to generated report
        """
        report = {
            "period": period,
            "generated_at": datetime.utcnow().isoformat(),
            "metrics": metrics,
        }
        
        # Save report
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        report_path = self.output_dir / f"live_performance_{period}_{timestamp}.json"
        with open(report_path, "w") as f:
            json.dump(report, f, indent=2)
        
        logger.info("Generated live performance report", path=str(report_path))
        
        return str(report_path)