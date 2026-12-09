
import socket
import threading
import json
import random
import time

HOST = "0.0.0.0"
PORT = 5555

WIDTH = 30
HEIGHT = 20
TICK_RATE = 0.12

clients = {}
clients_lock = threading.Lock()
game_lock = threading.Lock()

snakes = []
directions = []
scores = [0, 0]
food = (15, 10)
game_over = False


def create_food():
    occupied = set()

    for snake in snakes:
        for segment in snake:
            occupied.add(tuple(segment))

    available = []

    for x in range(WIDTH):
        for y in range(HEIGHT):
            if (x, y) not in occupied:
                available.append((x, y))

    if len(available) == 0:
        return None

    return random.choice(available)


def reset_game():
    global snakes, directions, scores, food, game_over

    snakes = [
        [(5, 10), (4, 10), (3, 10)],
        [(24, 10), (25, 10), (26, 10)]
    ]

    directions = [(1, 0), (-1, 0)]
    scores = [0, 0]
    game_over = False
    food = create_food()


def handle_client(client, player_number):
    print(f"Player {player_number + 1} connected.")

    try:
        client.sendall(
            (json.dumps({
                "type": "welcome",
                "player": player_number + 1
            }) + "\n").encode("utf-8")
        )

        buffer = ""

        while True:
            data = client.recv(1024)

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

                with game_lock:
                    if message.get("type") == "direction":
                        new_direction = message.get("direction")

                        if (
                            isinstance(new_direction, list)
                            and len(new_direction) == 2
                            and all(value in (-1, 0, 1) for value in new_direction)
                        ):
                            dx, dy = new_direction
                            old_dx, old_dy = directions[player_number]

                            # Do not allow the snake to reverse into itself.
                            if (dx, dy) != (-old_dx, -old_dy):
                                directions[player_number] = (dx, dy)

                    elif message.get("type") == "restart":
                        reset_game()

    except (OSError, ConnectionError):
        pass

    finally:
        with clients_lock:
            if clients.get(player_number) is client:
                del clients[player_number]

        try:
            client.close()
        except OSError:
            pass

        print(f"Player {player_number + 1} disconnected.")


def accept_players(server):
    while True:
        client, address = server.accept()

        with clients_lock:
            free_slots = [
                number for number in range(2)
                if number not in clients
            ]

            if not free_slots:
                client.close()
                continue

            player_number = free_slots[0]
            clients[player_number] = client

        print(f"Connection received from {address}")

        thread = threading.Thread(
            target=handle_client,
            args=(client, player_number),
            daemon=True
        )
        thread.start()

        with game_lock:
            reset_game()


def update_game():
    global food, game_over

    if game_over:
        return

    new_heads = []

    for player_number in range(2):
        head_x, head_y = snakes[player_number][0]
        dx, dy = directions[player_number]

        new_heads.append((head_x + dx, head_y + dy))

    # Check walls.
    for head_x, head_y in new_heads:
        if (
            head_x < 0 or head_x >= WIDTH
            or head_y < 0 or head_y >= HEIGHT
        ):
            game_over = True
            return

    # Check collisions with the other snake and each snake's own body.
    for player_number in range(2):
        other_player = 1 - player_number
        head = new_heads[player_number]

        own_body = snakes[player_number][:-1]
        other_body = snakes[other_player]

        if head in own_body or head in other_body:
            game_over = True
            return

    # Move both snakes.
    for player_number in range(2):
        snakes[player_number].insert(0, new_heads[player_number])

    # Eat food and grow.
    for player_number in range(2):
        if food is not None and new_heads[player_number] == food:
            scores[player_number] += 1
            food = create_food()
        else:
            snakes[player_number].pop()

    if food is None:
        game_over = True


def send_game_state():
    with game_lock:
        state = {
            "type": "state",
            "width": WIDTH,
            "height": HEIGHT,
            "snakes": snakes,
            "scores": scores,
            "food": food,
            "game_over": game_over
        }

        message = (json.dumps(state) + "\n").encode("utf-8")

    with clients_lock:
        connected_clients = list(clients.values())

    for client in connected_clients:
        try:
            client.sendall(message)
        except OSError:
            pass


def main():
    reset_game()

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(2)

    print("Multiplayer Snake server started.")
    print("Waiting for players on port 5555...")

    accept_thread = threading.Thread(
        target=accept_players,
        args=(server,),
        daemon=True
    )
    accept_thread.start()

    try:
        while True:
            start_time = time.time()

            with clients_lock:
                player_count = len(clients)

            if player_count == 2:
                with game_lock:
                    update_game()

            send_game_state()

            elapsed = time.time() - start_time
            time.sleep(max(0, TICK_RATE - elapsed))

    except KeyboardInterrupt:
        print("Server shutting down.")

    finally:
        server.close()


if __name__ == "__main__":
    main()
