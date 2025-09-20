from . import *
import math
import random

GOALIE_ID = 0
DEFENDER_ID = 1
ATTACKER_A_ID = 2
ATTACKER_B_ID = 3

def get_strategy(team: int):
    """This function tells the engine what strategy you want your bot to use"""
    
    # team == 0 means I am on the left
    # team == 1 means I am on the right
    
    if team == 0:
        print("Hello! I am team A (on the left)")
        return Strategy(balanced_formation, role_based_logic_1)
    else:
        print("Hello! I am team B (on the right)")
        return Strategy(goalee_formation, ball_chase)
    
    # NOTE when actually submitting your bot, you probably want to have the SAME strategy for both
    # sides.

def goalee_formation(score: Score) -> List[Vec2]:
    """The engine will call this function every time the field is reset:
    either after a goal, if the ball has not moved for too long, or right before endgame"""
    
    config = get_config()
    field = config.field.bottom_right()
    
    return [
        Vec2(field.x * 0.1, field.y * 0.5),
        Vec2(field.x * 0.4, field.y * 0.4),
        Vec2(field.x * 0.4, field.y * 0.5),
        Vec2(field.x * 0.4, field.y * 0.6),
    ]

def balanced_formation(score: Score) -> List[Vec2]:
    config = get_config()
    field = config.field.bottom_right()
    return [
        Vec2(field.x * 0.1, field.y * 0.5),
        Vec2(field.x * 0.3, field.y * 0.5),
        Vec2(field.x * 0.45, field.y * 0.25),
        Vec2(field.x * 0.45, field.y * 0.75),
    ]

def ball_chase(game: GameState) -> List[PlayerAction]:
    """Very simple strategy to chase the ball and shoot on goal"""
    
    config = get_config()
    
    # NOTE Do not worry about what side your bot is on! 
    # The engine mirrors the world for you if you are on the right, 
    # so to you, you always appear on the left.
    
    return [
        PlayerAction(
            game.ball.pos - game.players[i].pos,
            config.field.goal_other() - game.players[i].pos
        ) 
        for i in range(NUM_PLAYERS)
    ]

def do_nothing(game: GameState) -> List[PlayerAction]:
    """This strategy will do nothing :("""
    
    return [
        PlayerAction(Vec2(0, 0), None) 
        for _ in range(NUM_PLAYERS)
    ]

def role_based_logic_1(game: GameState) -> List[PlayerAction]:
    # Setup Variables
    actions = [PlayerAction(Vec2(0,0), None) for _ in range(NUM_PLAYERS)]
    config = get_config()
    myPlayers = game.team(Team.Self)
    otherPlayers = game.team(Team.Other)
    ballPos = game.ball.pos
    ourGoalPos = config.field.goal_self()
    otherGoalPos = config.field.goal_other()
    ballOwner = game.ball_owner
    weHaveBall = ballOwner is not None and game.team_of(ballOwner) == Team.Self
    TheyHaveBall = ballOwner is not None and game.team_of(ballOwner) == Team.Other
    freeBall = game.is_ball_free

    #Player 1 -> Goalie
    goalie = myPlayers[GOALIE_ID]
    goalieYPos = ourGoalPos.y + (ballPos.y - ourGoalPos.y) * 0.5
    maxYDist = config.goal.normal_height / 2.0 + config.player.radius
    goalieYPos = max(ourGoalPos.y - maxYDist, min(ourGoalPos.y + maxYDist, goalieYPos))
    goalieTargetPos = Vec2(config.field.width * 0.08, goalieYPos)
    actions[GOALIE_ID] = PlayerAction(goalieTargetPos - goalie.pos, None)

    #Players 2-4 -> Defenders + Attackers
    fieldPlayers = [p for p in myPlayers if p.id != GOALIE_ID]
    if weHaveBall:
        dribbler = myPlayers[ballOwner]
        goalHeight = config.goal.normal_height
        shotOffset = (goalHeight / 2.0) - config.ball.radius * 2
        shotTargetY = otherGoalPos.y + (shotOffset if dribbler.pos.y < config.field.height / 2 else -shotOffset)
        shotTarget = Vec2(otherGoalPos.x, shotTargetY)
        actions[dribbler.id] = PlayerAction(otherGoalPos - dribbler.pos, shotTarget - dribbler.pos)
        for p in fieldPlayers:
            if p.id == dribbler.id:
                continue
            supportPos = Vec2(dribbler.pos.x + 50, p.pos.y)
            actions[p.id] = PlayerAction(supportPos - p.pos, None)
    elif TheyHaveBall:
        opponentDribbler = otherPlayers[ballOwner - NUM_PLAYERS]
        defender = myPlayers[DEFENDER_ID]
        interceptPos = opponentDribbler.pos + (ourGoalPos - opponentDribbler.pos).normalize() * config.player.pickup_radius
        actions[DEFENDER_ID] = PlayerAction(interceptPos - defender.pos, None)

        for i in [ATTACKER_A_ID, ATTACKER_B_ID]:
            attackers = myPlayers[i]
            actions[i] = PlayerAction(opponentDribbler.pos - attackers.pos, None)
    elif freeBall:
        chaser = findClosestPlayer(ballPos, fieldPlayers)
        shotTarget = otherGoalPos - chaser.pos
        actions[chaser.id] = PlayerAction(ballPos - chaser.pos, shotTarget)

        for p in fieldPlayers:
            if p.id == chaser.id:
                continue
            homePos = balanced_formation(game.score)[p.id]
            actions[p.id] = PlayerAction(homePos - p.pos, None)
    return actions





def findClosestPlayer(target_pos: Vec2, players: List[PlayerState]) -> PlayerState:
    return min(players, key=lambda p: p.pos.dist_sq(target_pos))


