"""
Submarine Depth Charge Hunt Game: Submarine captains hunt sonar contacts, evade depth charges and slip through patrol lines.
Seeded auto-play demo: no input needed, standard library only.
"""
import random
import statistics
from dataclasses import dataclass, field


def clamp(value, low=0.0, high=1.0):
    return max(low, min(high, value))


def medal_for(rank):
    return {1: "gold", 2: "silver", 3: "bronze"}.get(rank, "-")


@dataclass
class Player:
    """A competitor with skill, stamina and a running score."""
    name: str
    skill: float
    stamina: float = 100.0
    score: int = 0
    wins: int = 0
    attempts: int = 0
    successes: int = 0
    best_turn: int = 0
    history: list = field(default_factory=list)

    @property
    def success_rate(self):
        return self.successes / self.attempts if self.attempts else 0.0

    def rest(self, amount=6.0):
        self.stamina = min(100.0, self.stamina + amount)


@dataclass
class TurnResult:
    round_no: int
    player: str
    action: str
    points: int
    success: bool
    note: str


# Each action: (name, base_points, risk 0-1, stamina_cost)
ACTIONS = [('Sonar sweep', 20, 0.25, 6), ('Torpedo run', 44, 0.6, 12), ('Silent running', 16, 0.1, 3), ('Dive below thermocline', 26, 0.35, 8), ('Surface and recharge', 18, 0.3, 5)]


class SubmarineHuntGame:
    """Auto-playing match engine with topic-specific scoring rules."""

    def __init__(self, seed=42, rounds=10):
        self.rng = random.Random(seed)
        self.rounds = rounds
        self.players = [Player(name, skill) for name, skill in [('Capt. Deep', 86), ('Capt. Wave', 79), ('Capt. Reef', 83), ('Capt. Tide', 76)]]
        self.results = []
        self.round_winners = []

    def choose_action(self, player, round_no):
        """Pick an action: tired players play safe, leaders take risks."""
        ranked = sorted(self.players, key=lambda p: p.score, reverse=True)
        leading = ranked[0] is player and round_no > 2
        if player.stamina < 35:
            pool = [a for a in ACTIONS if a[3] <= 6] or ACTIONS
        elif leading:
            pool = sorted(ACTIONS, key=lambda a: a[1], reverse=True)[:3]
        else:
            pool = ACTIONS
        # Skill nudges the choice toward higher-value actions.
        weights = [1.0 + a[1] / 60.0 * (player.skill / 100.0) for a in pool]
        return self.rng.choices(pool, weights=weights, k=1)[0]

    def resolve_turn(self, player, action, round_no):
        """Resolve one turn, then apply this game's special rule."""
        action_name, base_points, risk, stamina_cost = action
        player.attempts += 1
        fatigue = 1.0 - (100.0 - player.stamina) / 220.0
        success_chance = clamp(0.30 + player.skill / 180.0 - risk * 0.28, 0.05, 0.95)
        success = self.rng.random() < success_chance
        if success:
            points = int(base_points * (0.55 + player.skill / 110.0) * fatigue)
            player.successes += 1
            note = "success"
        else:
            points = int(base_points * 0.12)
            note = "miss"
        roll = self.rng.random()
        if action_name == "Torpedo run" and success and roll > 0.62:
            points += 34
            note = "direct hit on the convoy escort"
        elif action_name == "Silent running" and success:
            player.stamina = min(100.0, player.stamina + 14)
            note = "undetected, crew rested"
        elif action_name == "Sonar sweep" and not success:
            player.stamina = max(0.0, player.stamina - 10)
            note = "ping gave away position, depth charges incoming"
        elif action_name == "Surface and recharge" and roll < 0.2:
            points = max(0, points - 10)
            note = "spotted by patrol aircraft"
        points = max(0, points)
        player.score += points
        player.best_turn = max(player.best_turn, points)
        player.history.append(points)
        player.stamina = max(0.0, player.stamina - stamina_cost)
        if round_no % 4 == 0:
            player.rest()
        result = TurnResult(round_no, player.name, action_name, points, success, note)
        self.results.append(result)
        return result

    def play_round(self, round_no):
        turn_results = []
        for player in self.players:
            action = self.choose_action(player, round_no)
            turn_results.append(self.resolve_turn(player, action, round_no))
        winner = max(turn_results, key=lambda r: r.points)
        self.round_winners.append(winner.player)
        for player in self.players:
            if player.name == winner.player:
                player.wins += 1
        return turn_results, winner

    def play_match(self):
        print("=" * 68)
        print("Submarine Depth Charge Hunt Game - seeded auto-play match")
        print("=" * 68)
        for round_no in range(1, self.rounds + 1):
            turn_results, winner = self.play_round(round_no)
            line = " | ".join(f"{r.player}: {r.action} +{r.points} ({r.note})"
                               for r in turn_results)
            print(f"Round {round_no:2d}: {line}")
            print(f"          round winner: {winner.player} (+{winner.points})")
        return self.leaderboard()

    def leaderboard(self):
        return sorted(self.players, key=lambda p: (p.score, p.wins), reverse=True)

    def stats(self):
        all_points = [r.points for r in self.results]
        return {
            "turns_played": len(self.results),
            "total_points": sum(all_points),
            "mean_points_per_turn": round(statistics.mean(all_points), 2),
            "best_single_turn": max(all_points),
            "overall_success_rate": round(
                sum(p.successes for p in self.players) /
                max(1, sum(p.attempts for p in self.players)), 3),
        }

    def report(self):
        print("-" * 68)
        print("Final submarine standings (patrol points):")
        for rank, player in enumerate(self.leaderboard(), start=1):
            print(f"{rank}. {player.name:18s} score={player.score:4d} "
                  f"round_wins={player.wins} success={player.success_rate:.0%} "
                  f"best_turn={player.best_turn} stamina={player.stamina:.0f} "
                  f"[{medal_for(rank)}]")
        for key, value in self.stats().items():
            print(f"{key:26s} {value}")
        champion = self.leaderboard()[0]
        print(f"Champion: {champion.name} with {champion.score} points!")


def run_tournament():
    """Replay three seeded matches to check who is most consistent."""
    print("\nConsistency check across 3 seeded matches:")
    titles = {}
    for seed in (11, 22, 33):
        game = SubmarineHuntGame(seed=seed)
        for round_no in range(1, game.rounds + 1):
            game.play_round(round_no)
        champion = game.leaderboard()[0]
        titles[champion.name] = titles.get(champion.name, 0) + 1
        print(f"  seed {seed}: champion {champion.name} ({champion.score} pts)")
    print("Titles:", titles)


def main():
    game = SubmarineHuntGame(seed=42)
    game.play_match()
    game.report()
    run_tournament()


if __name__ == "__main__":
    main()
