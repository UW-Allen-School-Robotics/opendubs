# Driving Spot from your traffic controller: a briefing

Your controller drives our Spot by sending it velocity requests over a WebSocket, about 20 a second.
Our player on Spot's Orin computer turns each one into a Spot command. On 2026-12-01 it walked Spot
forward, along a gentle curve and back, at 0.1 m/s, from a script like the one you will write. It
accepted every request, and Spot took each one in about 25 ms.

Your controller keeps the robots apart, using MOCAP. Our side keeps Spot inside its walking limits and
holds the E-Stop.

## Who does what

- **You** send velocity requests and decide where Spot goes.
- **Our operator** stands Spot up, holds STOP for the whole session, and switches **Live** on in the
  player's operator page. Spot ignores your requests until Live is on.
- **The player** clamps every request to the limits below and refuses anything it can't send. It stops
  Spot when the operator presses STOP or when the operator page goes quiet for a second.

## Connecting

You reach the player through an SSH tunnel to the Orin, with the key you gave us. The key can open
this one tunnel and nothing else: no shell and no other port. It works until the end of 31 December
2026. Keep its private half to yourselves, and never put it in a repository or a chat.

```sh
ssh -N -L 8100:127.0.0.1:8100 traffic@ORIN_ADDRESS
```

Our operator gives you `ORIN_ADDRESS` on the day; it depends on the Wi-Fi network Spot is on. Leave
that command running. Your controller then connects to `ws://127.0.0.1:8100/live`. One controller can
connect at a time.

## The messages

Send one JSON message per request:

```json
{"seq": 12, "vx": 0.2, "vy": 0.0, "wz": 0.1}
```

- `vx` is metres per second forward and `vy` is metres per second to Spot's left. `wz` is radians per
  second, counter-clockwise seen from above. All three are in Spot's own body frame.
- `seq` is an integer that goes up with every request. A request whose `seq` isn't higher than the last
  one is refused. It starts again on each new connection.
- Send about 20 requests a second, steadily.

Each request gets one reply:

```json
{"seq": 12, "result": "sent", "sent": {"vx": 0.2, "vy": 0.0, "wz": 0.1}}
```

- `"sent"`: Spot got the request as you sent it.
- `"limited"`: Spot got it clamped to the limits. `sent` shows what Spot actually got, and `reason`
  says why.
- `"refused"`: Spot got nothing. `reason` says why. Typical reasons: Live is off, the E-Stop is
  stopped, Spot isn't standing, a `seq` out of order, a value that isn't a number. If a new request
  arrives while Spot is still taking the one before, the older waiting one is refused as superseded.

## What Spot does

- Each request holds for 0.4 s after the player sends it. **When your requests stop, Spot stands still
  within 0.4 s.** So to stop, stop sending, or send zeros.
- Spot's speed is held to 0.35 m/s along the ground and its turn to 30 degrees a second.
- Spot walks with its usual trot. Its own obstacle avoidance stays on, so Spot can slow down, stop or
  step round something it sees, the other robot included. Plan your paths with room for that.
- Spot reports no position back. Use MOCAP for where it is.

## Developing without Spot

Run our player with a fake Spot on your own computer. It speaks exactly the same protocol, and its
replies add `fake_pose`: where the fake Spot would be after the velocities you sent. You need
[uv](https://docs.astral.sh/uv/).

```sh
cd software/spot
uv run --no-project --python 3.12 --with 'bosdyn-client==5.1.4' --with fastapi --with 'uvicorn[standard]' \
    python spot_player.py --fake --live
```

1. Open the page it prints (http://127.0.0.1:8097/) and enter the pairing code it prints.
2. Press Connect, Release E-Stop, Power on + stand, then **Live on**.
3. Point your controller at `ws://127.0.0.1:8100/live`. With the fake there is no tunnel.

Keep that page visible. Like the real one, it stops the fake Spot if it's hidden.

`live_walk.py` is a small example client. It walks at a set velocity for a few seconds and prints the
replies:

```sh
uv run --no-project --python 3.12 --with websockets python live_walk.py \
    --url ws://127.0.0.1:8100/live --vx 0.1 --seconds 10
```

## At Spot

- Our operator says when you may start. Nothing moves before that.
- Start slowly: 0.1 m/s is what we have tried. We haven't yet measured Spot's stopping distance or how
  long it takes to answer a change in speed. Those are the next measurements.
- If anything looks wrong, stop sending, and tell the operator, who presses STOP.

The player's code is `live.py` and `spot_player.py` in this folder. `notes/design/spot-driver.md` has
the design, under "Live mode".
