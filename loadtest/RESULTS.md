# Load Test Results

Two runs of `loadtest/locustfile.py`, one minute each.

| Run | Users | Spawn rate | Requests | Failures | Median | Average | 95th % | Max | Requests/s |
|---|---|---|---|---|---|---|---|---|---|
| Normal | 30 | 5/s | 801 | **0 (0%)** | 18 ms | 39 ms | 280 ms | 408 ms | 14.0 |
| Stress | 100 | 10/s | 2,521 | **0 (0%)** | 31 ms | 71 ms | 280 ms | 1,048 ms | 43.1 |

Raw numbers: `results/normal_stats.csv` and `results/stress_stats.csv`. Both failure files are empty.

## Environment

These numbers describe this setup only, not production capacity:

- One Uvicorn worker, SQLite database, cache disabled (no Redis)
- A laptop with 5.8 GB RAM
- Locust ran on the **same machine** as the API, so both competed for the same CPU

## Per-endpoint results

| Endpoint | Median (30 → 100 users) | 95th % (30 → 100 users) |
|---|---|---|
| `GET /health` | 6 → 10 ms | 10 → 32 ms |
| `GET /expenses/{id}` (missing, 404) | 8 → 13 ms | 18 → 53 ms |
| `GET /expenses/{id}` | 10 → 17 ms | 20 → 81 ms |
| `POST /refresh` | 7 → 9 ms | 11 → 26 ms |
| `GET /expenses` | 19 → 47 ms | 49 → 200 ms |
| `PUT /expenses/{id}` | 21 → 33 ms | 44 → 200 ms |
| `POST /expenses` | 25 → 41 ms | 180 → 340 ms |
| `POST /login` | 280 → 270 ms | 300 → 390 ms |
| `POST /register` | 310 → 400 ms | 407 → 710 ms |

## Findings

**1. No errors at either load.**
Every request returned the expected status and body. Throughput rose from 14 to 43 requests per second when users went from 30 to 100, so the server was not saturated.

**2. Login and register are the slowest endpoints, by design.**
They take about 280 ms because passwords are hashed with bcrypt, which is deliberately slow to make password cracking expensive. The time stays almost the same under load, which shows it is CPU work, not waiting. This is the right trade-off, but it makes these endpoints the easiest to overload, so they should be rate-limited in production.

**3. `GET /expenses` gets slower as data grows.**
Its median went from 19 to 47 ms. The simulated users keep creating expenses, and this endpoint returns all of them, so every response gets bigger. Fixes: pagination, and the Redis cache (enabled in Docker, off in this run).

**4. Writes slow down more than reads.**
`POST /expenses` reached a 1 second maximum at 100 users. SQLite allows only one writer at a time, so concurrent writes wait for each other. PostgreSQL, used in the Docker setup, handles concurrent writes much better.

**5. The error path stays fast.**
The structured 404 response (`expense_not_found`) answered in 8 to 13 ms, so the custom exception handler adds no meaningful cost.

## Recommendations

1. Add pagination to `GET /expenses`.
2. Run with Redis enabled, so repeated reads skip the database.
3. Use PostgreSQL (as in `docker-compose.yml`) instead of SQLite for real traffic.
4. Rate-limit `/login` and `/register`.
5. Run several Uvicorn workers in production.
6. Run Locust on a different machine from the API for more accurate numbers.
