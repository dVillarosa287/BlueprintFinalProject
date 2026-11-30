# BluePrint Stocks

Takes stock data from Yahoo Finance, runs performance and risk analyses on it
(all-time return, CAGR, volatility, max drawdown, Value at Risk, Sharpe ratio, beta),
and stores the reports and analyses in Supabase. Users make an account with a
username and password and can create and edit reports tied to their own account.

## How the pieces connect

```
Next.js frontend
      │  1. log in with username + password  -> gets back a token
      │  2. every request sends "Authorization: Bearer <token>"
      ▼
FastAPI backend ──► backend/data/users.json     (usernames + hashed passwords)
      │         ──► backend/data/sessions.json  (who is logged in)
      │         ──► pipeline/ (yfinance + pandas + numpy) ──► Yahoo Finance
      │
      │  secret key, every query filtered by user_id
      ▼
Supabase Postgres (reports + analyses tables)
```

### How login works
- **Sign up:** the password is hashed (PBKDF2 with a random salt) and saved in `users.json`.
  The real password is never stored anywhere.
- **Log in:** we hash what you typed the same way and compare it to the saved hash. If it
  matches, we make a random token, save it in `sessions.json`, and send it to the browser.
- **Every request after that:** the browser sends the token, and the backend looks it up to
  know who you are. Logging out deletes the token. Tokens expire after 7 days.

## Project layout

```
run.sh                         one command to set up + start everything

supabase/migrations/
  001_create_tables.sql        reports + analyses tables
  002_row_level_security.sql   locks the tables so only the backend can use them

backend/
  run_pipeline.py              try the analysis from the terminal
  data/                        users.json + sessions.json (created automatically, not in git)
  app/
    main.py                    starts FastAPI, CORS, error handling
    config.py                  reads .env settings
    auth.py                    checks the login token on each request
    database.py                the Supabase client
    schemas.py                 shape of the data in and out (Pydantic)
    accounts/
      passwords.py             hashing + checking passwords
      json_file.py             safe reading/writing of the JSON files
      user_store.py            sign up + check login (users.json)
      session_store.py         login tokens (sessions.json)
    routers/
      auth_routes.py           signup / login / logout / me endpoints
      reports.py               report endpoints
    services/report_service.py connects the pipeline to the database
    pipeline/
      fetch_data.py            downloads prices from Yahoo Finance
      metrics.py               all the finance math
      analyzer.py              runs the whole pipeline
  tests/
    test_metrics.py            tests the math with fake prices
    test_accounts.py           tests sign up, login, logout

frontend/src/
  lib/api.ts                   functions that call the backend (login, reports...)
  lib/session.ts               saves the login token in the browser
  lib/format.ts                number formatting helpers
  hooks/useSession.ts          "is someone logged in?"
  types/report.ts              TypeScript types matching schemas.py
  components/                  Navbar, login form, report form, metrics table, auth guard
  app/                         the pages (login, dashboard, new, view, edit)
```

## Setup

### 1. Supabase
1. Create a project at [supabase.com](https://supabase.com).
2. In the **SQL Editor**, run `001_create_tables.sql`, then `002_row_level_security.sql`.
3. From *Project Settings → API*, copy the **Project URL** and the **secret key**
   (called `service_role` or `secret`, **not** the anon/publishable key).
   Keep this key private: it only goes in `backend/.env`, never on GitHub.

### 2. Run it
```bash
./run.sh
```
The first time, this installs everything (Python packages, Node.js if you don't have it,
and the frontend packages) and asks for your Supabase URL and secret key. Then it starts the
backend (http://localhost:8000) and the website (http://localhost:3000).
Press **Ctrl+C** to stop both.

Other commands:

| Command | What it does |
|---|---|
| `./run.sh` | Set up (first time) and start the app |
| `./run.sh setup` | Only install everything |
| `./run.sh test` | Run the backend tests |
| `./run.sh analyze AAPL` | Run the analysis in the terminal (no login or Supabase needed) |
| `./run.sh keys` | Re-enter your Supabase URL and secret key |

The only thing you need installed is Python 3.10+.

## API endpoints

Everything except signup and login needs `Authorization: Bearer <token>`.

| Method | Path | What it does |
|---|---|---|
| POST | `/api/auth/signup` | Make an account (`{username, password}`), get a token |
| POST | `/api/auth/login` | Log in, get a token |
| POST | `/api/auth/logout` | Delete the token |
| GET | `/api/auth/me` | Who am I? |
| GET | `/api/reports` | List my reports |
| POST | `/api/reports` | Create a report and run its analysis |
| GET | `/api/reports/{id}` | Get a report and its latest analysis |
| PATCH | `/api/reports/{id}` | Edit a report (re-runs the analysis if the ticker, dates, benchmark or risk-free rate changed) |

You can try them all at http://localhost:8000/docs while the app is running.

## The metrics

| Metric | Formula |
|---|---|
| All-time return | last price / first price − 1 |
| CAGR | (last / first)^(1 / years) − 1 |
| Volatility | std(daily returns) × √252 |
| Max drawdown | lowest value of (price / running peak − 1) |
| VaR (95%, 1-day) | −(5th percentile of daily returns) |
| Sharpe ratio | mean(daily return − rf/252) / std × √252 |
| Beta | cov(stock, benchmark) / var(benchmark) |

Prices are adjusted for splits and dividends. Leaving the start date blank uses the stock's full history.
