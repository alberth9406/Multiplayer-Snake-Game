

import pygame
import random

pygame.init()

CELL_SIZE = 20
WIDTH = 600
HEIGHT = 400

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Multiplayer Snake")

clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 30)
big_font = pygame.font.SysFont(None, 36)

# Player 1: green snake using arrow keys
snake1 = [(100, 100), (80, 100), (60, 100)]
direction1 = (CELL_SIZE, 0)
score1 = 0

# Player 2: blue snake using WASD keys
snake2 = [(500, 300), (520, 300), (540, 300)]
direction2 = (-CELL_SIZE, 0)
score2 = 0

# Creating food for snakes
def create_food():
    while True:
        new_food = (
            random.randrange(0, WIDTH, CELL_SIZE),
            random.randrange(0, HEIGHT, CELL_SIZE)
        )

        if new_food not in snake1 and new_food not in snake2:
            return new_food


food = create_food()

running = True
game_over = False
last_move = pygame.time.get_ticks()

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            # Player 1 controls: arrow keys
            if event.key == pygame.K_UP and direction1 != (0, CELL_SIZE):
                direction1 = (0, -CELL_SIZE)
            elif event.key == pygame.K_DOWN and direction1 != (0, -CELL_SIZE):
                direction1 = (0, CELL_SIZE)
            elif event.key == pygame.K_LEFT and direction1 != (CELL_SIZE, 0):
                direction1 = (-CELL_SIZE, 0)
            elif event.key == pygame.K_RIGHT and direction1 != (-CELL_SIZE, 0):
                direction1 = (CELL_SIZE, 0)

            # Player 2 controls: WASD
            if event.key == pygame.K_w and direction2 != (0, CELL_SIZE):
                direction2 = (0, -CELL_SIZE)
            elif event.key == pygame.K_s and direction2 != (0, -CELL_SIZE):
                direction2 = (0, CELL_SIZE)
            elif event.key == pygame.K_a and direction2 != (CELL_SIZE, 0):
                direction2 = (-CELL_SIZE, 0)
            elif event.key == pygame.K_d and direction2 != (-CELL_SIZE, 0):
                direction2 = (CELL_SIZE, 0)

            # Restart the game
            if event.key == pygame.K_r and game_over:
                snake1 = [(100, 100), (80, 100), (60, 100)]
                direction1 = (CELL_SIZE, 0)
                score1 = 0

                snake2 = [(500, 300), (520, 300), (540, 300)]
                direction2 = (-CELL_SIZE, 0)
                score2 = 0

                food = create_food()
                game_over = False
                last_move = pygame.time.get_ticks()

    current_time = pygame.time.get_ticks()

    if not game_over and current_time - last_move >= 120:

        head1 = (
            snake1[0][0] + direction1[0],
            snake1[0][1] + direction1[1]
        )

        head2 = (
            snake2[0][0] + direction2[0],
            snake2[0][1] + direction2[1]
        )

        eating1 = head1 == food
        eating2 = head2 == food

        # Walls
        hit_wall1 = (
            head1[0] < 0 or head1[0] >= WIDTH
            or head1[1] < 0 or head1[1] >= HEIGHT
        )

        hit_wall2 = (
            head2[0] < 0 or head2[0] >= WIDTH
            or head2[1] < 0 or head2[1] >= HEIGHT
        )

        # Collisions w/ snake own body
        body1 = snake1 if eating1 else snake1[:-1]
        body2 = snake2 if eating2 else snake2[:-1]

        hit_self1 = head1 in body1
        hit_self2 = head2 in body2

        # Collision w/ other snake
        hit_other1 = head1 in snake2
        hit_other2 = head2 in snake1

        # Heads hit
        hit_heads = head1 == head2

        if (
            hit_wall1 or hit_wall2
            or hit_self1 or hit_self2
            or hit_other1 or hit_other2
            or hit_heads
        ):
            game_over = True

        else:
            # Move both snakes
            snake1.insert(0, head1)
            snake2.insert(0, head2)

            # Grow snakes + update scores
            if eating1:
                score1 += 1
            else:
                snake1.pop()

            if eating2:
                score2 += 1
            else:
                snake2.pop()

            # Create new food after snake eat
            if eating1 or eating2:
                food = create_food()

        last_move = current_time

    # Background
    screen.fill((25, 25, 25))

    # Player 1's green snake
    for segment in snake1:
        pygame.draw.rect(
            screen,
            (50, 220, 80),
            (segment[0], segment[1], CELL_SIZE - 2, CELL_SIZE - 2)
        )

    # Player 2's blue snake
    for segment in snake2:
        pygame.draw.rect(
            screen,
            (70, 140, 255),
            (segment[0], segment[1], CELL_SIZE - 2, CELL_SIZE - 2)
        )

    # Draw food
    pygame.draw.rect(
        screen,
        (240, 60, 60),
        (food[0], food[1], CELL_SIZE - 2, CELL_SIZE - 2)
    )

    # Display scores
    text1 = font.render(f"Player 1: {score1}", True, (50, 220, 80))
    text2 = font.render(f"Player 2: {score2}", True, (70, 140, 255))

    screen.blit(text1, (10, 10))
    screen.blit(text2, (400, 10))

    if game_over:
        message = big_font.render(
            "Game Over! Press R to restart",
            True,
            (255, 255, 255)
        )
        screen.blit(message, (100, 180))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
