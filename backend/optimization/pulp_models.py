import pulp
import numpy as np
from typing import List, Tuple, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class ResourceAllocationModel:
    """Base Linear Programming model for resource allocation"""
    
    def __init__(self, num_depots: int, num_locations: int,
                 distance_matrix: np.ndarray, time_matrix: np.ndarray,
                 supplies: List[float], demands: List[float]):
        
        self.num_depots = num_depots
        self.num_locations = num_locations
        self.distance_matrix = distance_matrix
        self.time_matrix = time_matrix
        self.supplies = supplies
        self.demands = demands
        
        # Decision variables
        self.x = None
        self.prob = None
        
    def build_cost_minimization_model(self) -> pulp.LpProblem:
        """Build cost minimization model"""
        self.prob = pulp.LpProblem("Resource_Allocation_Cost_Min", pulp.LpMinimize)
        
        # Decision variables
        self.x = pulp.LpVariable.dicts("x",
                                      ((i, j) for i in range(self.num_depots) 
                                             for j in range(self.num_locations)),
                                      lowBound=0,
                                      cat='Continuous')
        
        # Objective: minimize total transportation cost
        self.prob += pulp.lpSum(self.distance_matrix[i, j] * self.x[i, j]
                               for i in range(self.num_depots) 
                               for j in range(self.num_locations))
        
        # Supply constraints
        for i in range(self.num_depots):
            self.prob += pulp.lpSum(self.x[i, j] for j in range(self.num_locations)) <= self.supplies[i]
        
        # Demand constraints
        for j in range(self.num_locations):
            self.prob += pulp.lpSum(self.x[i, j] for i in range(self.num_depots)) >= self.demands[j]
        
        return self.prob
    
    def build_time_minimization_model(self) -> pulp.LpProblem:
        """Build response time minimization model"""
        self.prob = pulp.LpProblem("Resource_Allocation_Time_Min", pulp.LpMinimize)
        
        self.x = pulp.LpVariable.dicts("x",
                                      ((i, j) for i in range(self.num_depots) 
                                             for j in range(self.num_locations)),
                                      lowBound=0,
                                      cat='Continuous')
        
        # Objective: minimize total response time
        self.prob += pulp.lpSum(self.time_matrix[i, j] * self.x[i, j]
                               for i in range(self.num_depots) 
                               for j in range(self.num_locations))
        
        # Supply constraints
        for i in range(self.num_depots):
            self.prob += pulp.lpSum(self.x[i, j] for j in range(self.num_locations)) <= self.supplies[i]
        
        # Demand constraints
        for j in range(self.num_locations):
            self.prob += pulp.lpSum(self.x[i, j] for i in range(self.num_depots)) >= self.demands[j]
        
        return self.prob
    
    def solve(self, solver: Optional[pulp.LpSolver] = None) -> Dict[str, Any]:
        """Solve the model"""
        if self.prob is None:
            raise ValueError("Model not built. Call build_*_model first.")
        
        if solver is None:
            solver = pulp.PULP_CBC_CMD(msg=False)
        
        self.prob.solve(solver)
        
        # Extract solution
        allocation = np.zeros((self.num_depots, self.num_locations))
        
        for i in range(self.num_depots):
            for j in range(self.num_locations):
                if self.x[i, j].varValue is not None:
                    allocation[i, j] = self.x[i, j].varValue
        
        return {
            'status': pulp.LpStatus[self.prob.status],
            'objective_value': pulp.value(self.prob.objective),
            'allocation': allocation,
            'solve_time': self.prob.solutionTime
        }


class MultiObjectiveOptimization:
    """Multi-objective optimization for resource allocation"""
    
    def __init__(self, num_depots: int, num_locations: int,
                 distance_matrix: np.ndarray, time_matrix: np.ndarray,
                 priority_weights: np.ndarray,
                 supplies: List[float], demands: List[float]):
        
        self.num_depots = num_depots
        self.num_locations = num_locations
        self.distance_matrix = distance_matrix
        self.time_matrix = time_matrix
        self.priority_weights = priority_weights
        self.supplies = supplies
        self.demands = demands
        
        # Normalize matrices
        self.normalized_distance = self._normalize_matrix(distance_matrix)
        self.normalized_time = self._normalize_matrix(time_matrix)
        self.normalized_priority = self._normalize_priorities(priority_weights)
        
    def _normalize_matrix(self, matrix: np.ndarray) -> np.ndarray:
        """Normalize matrix to [0, 1] range"""
        if matrix.max() - matrix.min() > 0:
            return (matrix - matrix.min()) / (matrix.max() - matrix.min())
        return matrix
    
    def _normalize_priorities(self, priorities: np.ndarray) -> np.ndarray:
        """Normalize priority weights to [0, 1]"""
        if priorities.max() - priorities.min() > 0:
            return (priorities - priorities.min()) / (priorities.max() - priorities.min())
        return priorities
    
    def build_equity_objective(self, x: Dict, j: int) -> pulp.LpAffineExpression:
        """Build equity objective for location j"""
        total_allocation = pulp.lpSum(x[i, j] for i in range(self.num_depots))
        demand = self.demands[j]
        
        if demand > 0:
            # Minimize unmet demand
            return (demand - total_allocation) / demand
        else:
            return 0
    
    def solve_weighted_sum(self, weights: Dict[str, float]) -> Dict[str, Any]:
        """
        Solve multi-objective problem using weighted sum method
        
        Args:
            weights: Dictionary with keys 'cost', 'time', 'equity'
        """
        try:
            prob = pulp.LpProblem("Multi_Objective_Optimization", pulp.LpMinimize)
            
            # Decision variables
            x = pulp.LpVariable.dicts("x",
                                     ((i, j) for i in range(self.num_depots) 
                                            for j in range(self.num_locations)),
                                     lowBound=0,
                                     cat='Continuous')
            
            # Normalized objectives
            cost_objective = pulp.lpSum(self.normalized_distance[i, j] * x[i, j]
                                       for i in range(self.num_depots) 
                                       for j in range(self.num_locations))
            
            time_objective = pulp.lpSum(self.normalized_time[i, j] * x[i, j]
                                       for i in range(self.num_depots) 
                                       for j in range(self.num_locations))
            
            equity_objective = pulp.lpSum(
                self.build_equity_objective(x, j) * self.normalized_priority[j]
                for j in range(self.num_locations)
            )
            
            # Combined objective
            prob += (
                weights.get('cost', 0.33) * cost_objective +
                weights.get('time', 0.33) * time_objective +
                weights.get('equity', 0.34) * equity_objective
            )
            
            # Supply constraints
            for i in range(self.num_depots):
                prob += pulp.lpSum(x[i, j] for j in range(self.num_locations)) <= self.supplies[i]
            
            # Demand constraints
            for j in range(self.num_locations):
                prob += pulp.lpSum(x[i, j] for i in range(self.num_depots)) >= self.demands[j]
            
            # Solve
            solver = pulp.PULP_CBC_CMD(msg=False)
            prob.solve(solver)
            
            # Extract results
            allocation = np.zeros((self.num_depots, self.num_locations))
            for i in range(self.num_depots):
                for j in range(self.num_locations):
                    if x[i, j].varValue is not None:
                        allocation[i, j] = x[i, j].varValue
            
            # Calculate individual objectives
            actual_cost = np.sum(self.distance_matrix * allocation)
            actual_time = np.sum(self.time_matrix * allocation)
            
            # Calculate demand satisfaction
            satisfied_demand = np.sum(allocation, axis=0)
            demand_satisfaction = np.sum(satisfied_demand) / np.sum(self.demands) if np.sum(self.demands) > 0 else 0
            
            # Calculate equity score (Gini coefficient of allocation)
            equity_score = self._calculate_equity_score(satisfied_demand, self.demands)
            
            # Calculate depot utilization
            depot_utilization = np.sum(allocation, axis=1) / np.array(self.supplies)
            
            return {
                'status': pulp.LpStatus[prob.status],
                'objective_value': pulp.value(prob.objective),
                'allocation': allocation,
                'cost_objective': actual_cost,
                'time_objective': actual_time,
                'equity_score': equity_score,
                'demand_satisfaction': demand_satisfaction,
                'satisfied_demand': satisfied_demand.tolist(),
                'depot_utilization': depot_utilization.tolist(),
                'solve_time': prob.solutionTime
            }
            
        except Exception as e:
            logger.error(f"Error in weighted sum solution: {e}")
            raise
    
    def _calculate_equity_score(self, satisfied: np.ndarray, demands: np.ndarray) -> float:
        """Calculate equity score using Gini coefficient"""
        if len(satisfied) == 0 or np.sum(demands) == 0:
            return 0.0
        
        # Calculate satisfaction rates
        satisfaction_rates = []
        for s, d in zip(satisfied, demands):
            if d > 0:
                satisfaction_rates.append(min(s / d, 1.0))
            else:
                satisfaction_rates.append(1.0)
        
        satisfaction_rates = np.array(satisfaction_rates)
        
        # Sort satisfaction rates
        sorted_rates = np.sort(satisfaction_rates)
        n = len(sorted_rates)
        
        # Calculate Gini coefficient
        if n > 0 and np.sum(sorted_rates) > 0:
            index = np.arange(1, n + 1)
            gini = (np.sum((2 * index - n - 1) * sorted_rates)) / (n * np.sum(sorted_rates))
            return 1 - gini  # Higher is better
        else:
            return 0.0
    
    def solve_epsilon_constraint(self, epsilon: Dict[str, float]) -> Dict[str, Any]:
        """
        Solve using epsilon-constraint method
        """
        # Implementation for epsilon-constraint method
        # This is a placeholder for more advanced multi-objective optimization
        pass


class DynamicResourceAllocation(ResourceAllocationModel):
    """Dynamic resource allocation considering time-varying demands"""
    
    def __init__(self, num_depots: int, num_locations: int, num_periods: int,
                 distance_matrix: np.ndarray, time_matrix: np.ndarray,
                 supplies: List[float], demands: List[List[float]]):
        
        super().__init__(num_depots, num_locations, distance_matrix, time_matrix, 
                        supplies, demands[0] if demands else [])
        
        self.num_periods = num_periods
        self.time_varying_demands = demands
        
    def build_dynamic_model(self) -> pulp.LpProblem:
        """Build dynamic optimization model across time periods"""
        prob = pulp.LpProblem("Dynamic_Resource_Allocation", pulp.LpMinimize)
        
        # Decision variables for each time period
        x = {}
        for t in range(self.num_periods):
            x[t] = pulp.LpVariable.dicts(f"x_{t}",
                                        ((i, j) for i in range(self.num_depots) 
                                               for j in range(self.num_locations)),
                                        lowBound=0,
                                        cat='Continuous')
        
        # Inventory variables
        inventory = pulp.LpVariable.dicts("inventory",
                                         (i for i in range(self.num_depots)),
                                         lowBound=0,
                                         cat='Continuous')
        
        # Objective: minimize total cost across all periods
        prob += pulp.lpSum(
            pulp.lpSum(self.distance_matrix[i, j] * x[t][i, j]
                      for i in range(self.num_depots) 
                      for j in range(self.num_locations))
            for t in range(self.num_periods)
        )
        
        # Supply constraints with inventory
        for i in range(self.num_depots):
            for t in range(self.num_periods):
                if t == 0:
                    prob += pulp.lpSum(x[t][i, j] for j in range(self.num_locations)) <= self.supplies[i]
                else:
                    prob += (pulp.lpSum(x[t][i, j] for j in range(self.num_locations)) <= 
                            self.supplies[i] + inventory[i])
        
        # Demand constraints for each period
        for t in range(self.num_periods):
            for j in range(self.num_locations):
                prob += (pulp.lpSum(x[t][i, j] for i in range(self.num_depots)) >= 
                        self.time_varying_demands[t][j])
        
        # Inventory balance
        for i in range(self.num_depots):
            prob += (inventory[i] == 
                    self.supplies[i] - 
                    pulp.lpSum(x[t][i, j] for t in range(self.num_periods) 
                              for j in range(self.num_locations)))
        
        self.prob = prob
        self.x = x
        
        return prob


class StochasticResourceAllocation(ResourceAllocationModel):
    """Stochastic optimization considering demand uncertainty"""
    
    def __init__(self, num_depots: int, num_locations: int,
                 distance_matrix: np.ndarray, time_matrix: np.ndarray,
                 supplies: List[float], demand_scenarios: List[List[float]],
                 scenario_probabilities: List[float]):
        
        super().__init__(num_depots, num_locations, distance_matrix, time_matrix,
                        supplies, demand_scenarios[0])
        
        self.num_scenarios = len(demand_scenarios)
        self.demand_scenarios = demand_scenarios
        self.scenario_probabilities = scenario_probabilities
        
    def build_stochastic_model(self, risk_aversion: float = 0.0) -> pulp.LpProblem:
        """Build two-stage stochastic programming model"""
        prob = pulp.LpProblem("Stochastic_Resource_Allocation", pulp.LpMinimize)
        
        # First-stage decisions (pre-positioning)
        y = pulp.LpVariable.dicts("y",
                                 (i for i in range(self.num_depots)),
                                 lowBound=0,
                                 cat='Continuous')
        
        # Second-stage decisions (recourse actions)
        x = {}
        for s in range(self.num_scenarios):
            x[s] = pulp.LpVariable.dicts(f"x_{s}",
                                        ((i, j) for i in range(self.num_depots) 
                                               for j in range(self.num_locations)),
                                        lowBound=0,
                                        cat='Continuous')
        
        # Objective: minimize expected cost + risk penalty
        expected_cost = pulp.lpSum(
            self.scenario_probabilities[s] * pulp.lpSum(
                self.distance_matrix[i, j] * x[s][i, j]
                for i in range(self.num_depots) 
                for j in range(self.num_locations)
            )
            for s in range(self.num_scenarios)
        )
        
        # Add risk penalty (conditional value at risk)
        if risk_aversion > 0:
            # CVaR implementation
            var = pulp.LpVariable("VaR", lowBound=None)
            excess = pulp.LpVariable.dicts("excess",
                                          (s for s in range(self.num_scenarios)),
                                          lowBound=0)
            
            prob += expected_cost + risk_aversion * pulp.lpSum(
                self.scenario_probabilities[s] * excess[s]
                for s in range(self.num_scenarios)
            )
            
            for s in range(self.num_scenarios):
                scenario_cost = pulp.lpSum(
                    self.distance_matrix[i, j] * x[s][i, j]
                    for i in range(self.num_depots) 
                    for j in range(self.num_locations)
                )
                prob += scenario_cost - var <= excess[s]
        else:
            prob += expected_cost
        
        # First-stage constraints
        prob += pulp.lpSum(y[i] for i in range(self.num_depots)) <= sum(self.supplies)
        
        # Second-stage constraints for each scenario
        for s in range(self.num_scenarios):
            # Supply constraints
            for i in range(self.num_depots):
                prob += (pulp.lpSum(x[s][i, j] for j in range(self.num_locations)) <= 
                        y[i])
            
            # Demand constraints
            for j in range(self.num_locations):
                prob += (pulp.lpSum(x[s][i, j] for i in range(self.num_depots)) >= 
                        self.demand_scenarios[s][j])
        
        self.prob = prob
        self.y = y
        self.x = x
        
        return prob