
import socket
import threading
import json
import pygame

SERVER_IP = "127.0.0.1"
PORT = 5555

CELL_SIZE = 25
WIDTH = 30
HEIGHT = 20
SCREEN_WIDTH = WIDTH * CELL_SIZE
SCREEN_HEIGHT = HEIGHT * CELL_SIZE

BLACK = (20, 20, 20)
WHITE = (240, 240, 240)
GREEN = (50, 220, 80)
BLUE = (60, 150, 255)
RED = (255, 60, 60)
GRAY = (45, 45, 45)

player_number = None
game_state = None
connected = False

state_lock = threading.Lock()


def receive_messages(client):
    global player_number, game_state, connected

    buffer = ""

    try:
        while True:
            data = client.recv(4096)

            if not data:
                break

            buffer += data.decode("utf-8")

            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)

                if not line.strip():
                    continue

                try:
                    message = json.loads(line)
                except json.JSONDecodeError:
                    continue

                with state_lock:
                    if message.get("type") == "welcome":
                        player_number = message["player"]

                    elif message.get("type") == "state":
                        game_state = message

    except OSError:
        pass

    finally:
        connected = False


def send_message(client, message):
    try:
        client.sendall(
            (json.dumps(message) + "\n").encode("utf-8")
        )
    except OSError:
        pass


def draw_game(screen, font, small_font):
    screen.fill(BLACK)

    with state_lock:
        state = game_state
        player = player_number

    if state is None:
        text = font.render("Waiting for game...", True, WHITE)
        screen.blit(text, (20, 20))
        return

    snakes = state["snakes"]
    scores = state["scores"]
    food = state["food"]
    game_over = state["game_over"]

    # Draw the grid.
    for x in range(0, SCREEN_WIDTH, CELL_SIZE):
        pygame.draw.line(
            screen, GRAY,
            (x, 0), (x, SCREEN_HEIGHT)
        )

    for y in range(0, SCREEN_HEIGHT, CELL_SIZE):
        pygame.draw.line(
            screen, GRAY,
            (0, y), (SCREEN_WIDTH, y)
        )

    # Draw the food.
    if food is not None:
        food_x, food_y = food

        pygame.draw.rect(
            screen,
            RED,
            (
                food_x * CELL_SIZE + 2,
                food_y * CELL_SIZE + 2,
                CELL_SIZE - 4,
                CELL_SIZE - 4
            )
        )

    # Draw both snakes.
    snake_colors = [GREEN, BLUE]

    for i in range(len(snakes)):
        for segment_index in range(len(snakes[i])):
            x, y = snakes[i][segment_index]

            rectangle = (
                x * CELL_SIZE + 2,
                y * CELL_SIZE + 2,
                CELL_SIZE - 4,
                CELL_SIZE - 4
            )

            pygame.draw.rect(
                screen,
                snake_colors[i],
                rectangle
            )

    # Show scores.
    score_text = font.render(
        f"Player 1: {scores[0]}    Player 2: {scores[1]}",
        True,
        WHITE
    )
    screen.blit(score_text, (10, 5))

    if player is not None:
        controls = (
            "Arrow keys" if player == 1 else "WASD"
        )

        control_text = small_font.render(
            f"You are Player {player} | Controls: {controls}",
            True,
            WHITE
        )
        screen.blit(
            control_text,
            (10, SCREEN_HEIGHT - 22)
        )

    if game_over:
        overlay = pygame.Surface(
            (SCREEN_WIDTH, SCREEN_HEIGHT)
        )
        overlay.set_alpha(180)
        overlay.fill(BLACK)
        screen.blit(overlay, (0, 0))

        if scores[0] > scores[1]:
            result = "Player 1 wins!"
        elif scores[1] > scores[0]:
            result = "Player 2 wins!"
        else:
            result = "Game over! It's a tie!"

        result_text = font.render(
            result, True, WHITE
        )
        restart_text = small_font.render(
            "Press R to restart", True, WHITE
        )

        screen.blit(
            result_text,
            result_text.get_rect(
                center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 20)
            )
        )
        screen.blit(
            restart_text,
            restart_text.get_rect(
                center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20)
            )
        )


def main():
    global connected

    pygame.init()

    screen = pygame.display.set_mode(
        (SCREEN_WIDTH, SCREEN_HEIGHT)
    )
    pygame.display.set_caption("Multiplayer Snake")

    font = pygame.font.Font(None, 30)
    small_font = pygame.font.Font(None, 22)
    clock = pygame.time.Clock()

    client = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    try:
        client.connect((SERVER_IP, PORT))
        connected = True

        thread = threading.Thread(
            target=receive_messages,
            args=(client,),
            daemon=True
        )
        thread.start()

        print("Connected to the Snake server!")

        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.KEYDOWN:
                    with state_lock:
                        player = player_number

                    if event.key == pygame.K_ESCAPE:
                        running = False

                    elif event.key == pygame.K_r:
                        send_message(
                            client,
                            {"type": "restart"}
                        )

                    elif player == 1:
                        directions = {
                            pygame.K_UP: [0, -1],
                            pygame.K_DOWN: [0, 1],
                            pygame.K_LEFT: [-1, 0],
                            pygame.K_RIGHT: [1, 0]
                        }

                        if event.key in directions:
                            send_message(
                                client,
                                {
                                    "type": "direction",
                                    "direction": directions[event.key]
                                }
                            )

                    elif player == 2:
                        directions = {
                            pygame.K_w: [0, -1],
                            pygame.K_s: [0, 1],
                            pygame.K_a: [-1, 0],
                            pygame.K_d: [1, 0]
                        }

                        if event.key in directions:
                            send_message(
                                client,
                                {
                                    "type": "direction",
                                    "direction": directions[event.key]
                                }
                            )

            if not connected:
                print("Disconnected from the server.")
                running = False

            draw_game(screen, font, small_font)
            pygame.display.flip()
            clock.tick(60)

    except ConnectionRefusedError:
        print("Could not connect. Start server.py first.")

    except OSError as error:
        print(f"Connection error: {error}")

    finally:
        client.close()
        pygame.quit()


if __name__ == "__main__":
    main()
