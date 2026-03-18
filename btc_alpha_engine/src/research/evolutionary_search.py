"""Evolutionary hyperparameter search for BTC Alpha Engine."""
import random
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

from src.common.logging import get_logger

logger = get_logger(__name__)


class EvolutionarySearch:
    """Evolutionary search for model hyperparameters and feature subsets."""
    
    def __init__(
        self,
        population_size: int = 20,
        n_generations: int = 10,
        mutation_rate: float = 0.1,
        crossover_rate: float = 0.7,
        elitism: int = 2,
        random_state: int = 42,
    ):
        self.population_size = population_size
        self.n_generations = n_generations
        self.mutation_rate = mutation_rate
        self.crossover_rate = crossover_rate
        self.elitism = elitism
        
        random.seed(random_state)
        np.random.seed(random_state)
    
    def initialize_population(
        self,
        param_space: Dict[str, List[Any]],
        feature_names: List[str],
        max_features: int = 50,
    ) -> List[Dict]:
        """Initialize random population.
        
        Args:
            param_space: Dictionary of parameter names to possible values
            feature_names: List of all available features
            max_features: Maximum number of features to select
            
        Returns:
            List of individuals (parameter + feature subset)
        """
        population = []
        
        for _ in range(self.population_size):
            individual = {
                "params": {
                    k: random.choice(v) for k, v in param_space.items()
                },
                "features": random.sample(
                    feature_names,
                    k=random.randint(10, min(max_features, len(feature_names))),
                ),
            }
            population.append(individual)
        
        logger.info(
            "Initialized population",
            size=self.population_size,
            param_keys=list(param_space.keys()),
        )
        
        return population
    
    def evaluate_fitness(
        self,
        individual: Dict,
        fitness_fn: Callable[[Dict, List[str]], float],
    ) -> float:
        """Evaluate fitness of an individual.
        
        Args:
            individual: Individual with params and features
            fitness_fn: Function that takes (params, features) and returns score
            
        Returns:
            Fitness score
        """
        try:
            score = fitness_fn(individual["params"], individual["features"])
            return score
        except Exception as e:
            logger.error("Fitness evaluation failed", error=str(e))
            return -np.inf
    
    def select_parents(
        self,
        population: List[Dict],
        fitness_scores: List[float],
    ) -> List[Dict]:
        """Select parents using tournament selection.
        
        Args:
            population: Current population
            fitness_scores: Fitness scores for each individual
            
        Returns:
            Selected parents
        """
        parents = []
        
        for _ in range(len(population)):
            # Tournament selection
            tournament_size = 3
            tournament_indices = random.sample(
                range(len(population)),
                k=min(tournament_size, len(population)),
            )
            tournament_fitness = [fitness_scores[i] for i in tournament_indices]
            winner_idx = tournament_indices[np.argmax(tournament_fitness)]
            parents.append(population[winner_idx])
        
        return parents
    
    def crossover(
        self,
        parent1: Dict,
        parent2: Dict,
    ) -> Tuple[Dict, Dict]:
        """Perform crossover between two parents.
        
        Args:
            parent1: First parent
            parent2: Second parent
            
        Returns:
            Two offspring
        """
        if random.random() > self.crossover_rate:
            return parent1.copy(), parent2.copy()
        
        # Crossover parameters
        child1_params = {}
        child2_params = {}
        
        for key in parent1["params"]:
            if random.random() < 0.5:
                child1_params[key] = parent1["params"][key]
                child2_params[key] = parent2["params"][key]
            else:
                child1_params[key] = parent2["params"][key]
                child2_params[key] = parent1["params"][key]
        
        # Crossover features (intersection + random from union)
        features1 = set(parent1["features"])
        features2 = set(parent2["features"])
        
        common = list(features1 & features2)
        unique = list(features1 ^ features2)
        
        n_features1 = len(parent1["features"])
        n_features2 = len(parent2["features"])
        
        # Select from common and unique
        n_from_unique1 = min(n_features1 - len(common), len(unique) // 2)
        n_from_unique2 = min(n_features2 - len(common), len(unique) // 2)
        
        child1_features = common + random.sample(unique, k=n_from_unique1) if unique else common
        child2_features = common + random.sample(unique, k=n_from_unique2) if unique else common
        
        child1 = {"params": child1_params, "features": child1_features}
        child2 = {"params": child2_params, "features": child2_features}
        
        return child1, child2
    
    def mutate(
        self,
        individual: Dict,
        param_space: Dict[str, List[Any]],
        feature_names: List[str],
    ) -> Dict:
        """Mutate an individual.
        
        Args:
            individual: Individual to mutate
            param_space: Parameter space
            feature_names: All available features
            
        Returns:
            Mutated individual
        """
        mutated = individual.copy()
        mutated["params"] = individual["params"].copy()
        mutated["features"] = individual["features"].copy()
        
        # Mutate parameters
        for key in mutated["params"]:
            if random.random() < self.mutation_rate:
                mutated["params"][key] = random.choice(param_space[key])
        
        # Mutate features
        if random.random() < self.mutation_rate:
            # Add or remove a feature
            if random.random() < 0.5 and len(mutated["features"]) < len(feature_names):
                # Add feature
                available = set(feature_names) - set(mutated["features"])
                if available:
                    mutated["features"].append(random.choice(list(available)))
            elif len(mutated["features"]) > 5:
                # Remove feature
                mutated["features"].pop(random.randint(0, len(mutated["features"]) - 1))
        
        return mutated
    
    def search(
        self,
        param_space: Dict[str, List[Any]],
        feature_names: List[str],
        fitness_fn: Callable[[Dict, List[str]], float],
    ) -> Tuple[Dict, float]:
        """Run evolutionary search.
        
        Args:
            param_space: Parameter space
            feature_names: Available features
            fitness_fn: Fitness evaluation function
            
        Returns:
            Best individual and its fitness
        """
        # Initialize population
        population = self.initialize_population(param_space, feature_names)
        
        best_individual = None
        best_fitness = -np.inf
        
        for generation in range(self.n_generations):
            # Evaluate fitness
            fitness_scores = [
                self.evaluate_fitness(ind, fitness_fn) for ind in population
            ]
            
            # Track best
            gen_best_idx = np.argmax(fitness_scores)
            gen_best_fitness = fitness_scores[gen_best_idx]
            
            if gen_best_fitness > best_fitness:
                best_fitness = gen_best_fitness
                best_individual = population[gen_best_idx].copy()
            
            logger.info(
                "Generation complete",
                generation=generation,
                best_fitness=gen_best_fitness,
                overall_best=best_fitness,
            )
            
            # Elitism: keep best individuals
            sorted_indices = np.argsort(fitness_scores)[::-1]
            new_population = [population[i] for i in sorted_indices[:self.elitism]]
            
            # Select parents
            parents = self.select_parents(population, fitness_scores)
            
            # Generate offspring
            while len(new_population) < self.population_size:
                parent1 = random.choice(parents)
                parent2 = random.choice(parents)
                
                child1, child2 = self.crossover(parent1, parent2)
                
                child1 = self.mutate(child1, param_space, feature_names)
                child2 = self.mutate(child2, param_space, feature_names)
                
                new_population.append(child1)
                if len(new_population) < self.population_size:
                    new_population.append(child2)
            
            population = new_population
        
        logger.info(
            "Evolutionary search complete",
            best_fitness=best_fitness,
            best_params=best_individual["params"] if best_individual else None,
            n_features=len(best_individual["features"]) if best_individual else 0,
        )
        
        return best_individual, best_fitness