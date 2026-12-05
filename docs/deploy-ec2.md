# Deploying on one EC2 server (invite-only)

The plan for putting Document Copilot online on a single AWS EC2 server, usable only by people you add. It replaces the ECS + Amplify plan in [cloud.md](cloud.md) and is simpler and cheaper. Written 2026-12-05.

**Deployed 2026-12-05** at `https://argus.argussec.org`. Where the real server differs from the plan below: it runs **Amazon Linux 2023** (SSH user `ec2-user`, not `ubuntu`) on a **t3.micro** with 2 GB of swap, in **us-east-2** (Ohio). The app lives in `/opt/document-copilot/`, with its keys in `api.env` there. The config files are in [deploy/](../deploy/).

**Who does what:** steps marked **You** happen in a browser dashboard. Steps marked **Claude** are commands Claude runs from your PC once it can reach the server.

## How it fits together

```text
Browser ──HTTPS──> your domain ──> EC2 server
                                   ├─ Caddy: HTTPS certificate, serves the React files,
                                   │         passes /api/* to the backend
                                   └─ Backend container (FastAPI) ──> Supabase (data + logins)
                                                                 └──> OpenAI
```

- **One server, one address.** The frontend and backend share a domain, so there's no CORS setup and no Amplify.
- **Caddy** is a small web server that gets and renews a free HTTPS certificate on its own.
- **Supabase stays as it is.** No data moves.

## Who can get in

The real lock is the login. Every backend route except `/health` checks the Supabase login token with Supabase itself, on every request. Without an account you add, a visitor sees the sign-in page and nothing else. They can't ask questions, see chats or spend OpenAI money.

| Layer | What it does | Set up in |
|---|---|---|
| Sign-ups off | Nobody can create their own account, through the page or Supabase's API | Step 1 |
| You add each person | Only emails you create in Supabase can sign in | Step 1 |
| Removing someone | Delete them in Supabase. Their next request fails, because the backend checks with Supabase every time | Any time |
| SSH from your IP only | Only your computer can log in to the server itself | Step 3 |
| *Optional:* hide the sign-in page too | Cloudflare Access or an IP allowlist, so strangers can't even see the page | Later, if wanted |

The pilot doesn't need the optional layer. Add it only if even the sign-in page must be hidden.

## What it costs

Rough monthly figures, which vary by region:

| Item | Monthly |
|---|---|
| `t3.small` server, always on | ~$15–18 |
| 20 GB disk | ~$2 |
| Fixed public IP address | ~$4 |
| Domain name | ~$1 (about $10–15 a year) |
| **Total** | **~$22–25**, plus OpenAI per question |

Your spend limit of at least $75 covers this.

## Steps

### Step 1: Lock it down first (You)

Do this before the server exists.

1. **Supabase → Authentication → Sign In / Providers:** turn off **Allow new users to sign up**, and turn on **Confirm email**.
2. **Supabase → Authentication → Users → Add user → Create new user:** add yourself and each analyst with an email and a password, and tick **Auto confirm**. Send each person their password privately, never in a group chat. The app has no "change password" screen yet, so you set passwords here.
3. **OpenAI dashboard:** set a monthly budget limit on the project.

### Step 2: Get a domain name (You)

HTTPS needs a name, not a bare IP address. Pick one:

- **Recommended:** buy a cheap domain (about $10–15 a year) from Cloudflare Registrar, Porkbun or AWS Route 53.
- **Free:** a DuckDNS subdomain like `yourname.duckdns.org`. It works, but it's a hobby service.

You'll point it at the server in Step 4.

### Step 3: Launch the server (You)

In the **EC2** console → **Launch instance**:

| Setting | Choose |
|---|---|
| Name | `document-copilot` |
| OS image | **Ubuntu Server 24.04 LTS** |
| Architecture | **64-bit (x86)**. Arm types (`t4g` and so on) can't run your image. |
| Instance type | **t3.small**. If only free-tier types are allowed, `t3.micro`, and Claude adds swap space. |
| Key pair | **Create new**, RSA, `.pem`. Save it outside the project folder, for example `%USERPROFILE%\.ssh\document-copilot.pem`. AWS can't resend it. |
| Network | **SSH from My IP** only, plus tick **Allow HTTPS** and **Allow HTTP** from the internet. Don't open port 8000. |
| Storage | **20 GB gp3** |

Then go to **EC2 → Elastic IPs → Allocate**, and **Associate** it with the instance. That keeps the address fixed when the server restarts.

Send Claude the Elastic IP and the `.pem` path.

### Step 4: Point the domain at the server (You)

At your domain provider, add an **A record** for the domain, or a subdomain like `app.yourdomain.com`, pointing to the Elastic IP. It usually takes effect within minutes.

### Step 5: Prepare the server (Claude)

Over SSH:

- Install Docker and turn on automatic security updates. Ubuntu has these on by default; Claude checks.
- Add 2 GB of swap space if the server is a `t3.micro`.
- Create `/opt/document-copilot/` for the app.

### Step 6: Put the app on the server (Claude)

1. Build the backend image on your PC, which already works (tested 2026-12-04). Then copy it to the server with `docker save` and `scp`. No image registry is needed.
2. Copy `backend/.env` to `/opt/document-copilot/.env` with **the quotes around `DATABASE_URL` removed**, and make it readable only by its owner (`chmod 600`). It never goes into git or the image.
3. Set `ALLOWED_ORIGINS` in that file to `https://YOUR-DOMAIN`.
4. Build the frontend with `frontend/.env.production` set to:
   ```text
   VITE_API_BASE_URL=https://YOUR-DOMAIN/api
   VITE_SUPABASE_URL=https://your-project-ref.supabase.co
   VITE_SUPABASE_ANON_KEY=your-anon-key
   ```
   Then copy `frontend/dist` to the server.
5. Add two small files to the repo under `deploy/` and copy them over:
   - `compose.yaml` runs the backend and Caddy, restarting both automatically if the server reboots.
   - `Caddyfile` handles HTTPS for the domain, sends `/api/*` to the backend and serves the React files for everything else, falling back to `index.html` so refreshing `/login` works.
6. Start it with `docker compose up -d`.

### Step 7: Tell Supabase the address (You)

**Supabase → Authentication → URL Configuration:** set **Site URL** to `https://YOUR-DOMAIN`, and add `https://YOUR-DOMAIN/**` under **Redirect URLs**. Keep your localhost entry.

### Step 8: Test it (Both)

- [ ] `https://YOUR-DOMAIN` shows the sign-in page with a valid padlock.
- [ ] You can sign in, and a simple question streams back an answer.
- [ ] A citation opens, and **Open on SEC.gov** works.
- [ ] A hard multi-company question finishes, even if it takes over a minute.
- [ ] Refreshing on `/login` doesn't show a 404.
- [ ] Your chat is still there after signing out and back in.
- [ ] **Signing up with a new email fails.**
- [ ] An analyst you added can sign in from their own computer.
- [ ] `curl.exe https://YOUR-DOMAIN/api/threads` returns 401.
- [ ] `http://YOUR-DOMAIN` redirects to `https://`.
- [ ] Port 8000 isn't reachable from outside: `curl.exe http://ELASTIC-IP:8000/health` fails.
- [ ] The browser console shows no "Content Security Policy" errors.

## Day to day

| Task | How |
|---|---|
| Add a person | Supabase → Users → Add user (Step 1) |
| Remove a person | Supabase → Users → delete. Access stops on their next request. |
| Update the backend | Claude rebuilds the image, copies it over and restarts the container |
| Update the frontend | Claude rebuilds `dist` and copies it over. No restart needed. |
| Change a key | Edit `/opt/document-copilot/.env` on the server, then `docker compose up -d` |
| See errors | `docker compose logs api` on the server |
| Database change | `uv run alembic upgrade head` from `backend/` on your PC, before deploying code that needs it |
| Pause everything | **Stop** the instance in EC2. The disk and Elastic IP still cost a few dollars a month. |
| Remove everything | **Terminate** the instance and **release** the Elastic IP |

**Free Supabase projects pause after about a week without use.** If the app suddenly can't sign anyone in, restore the project from the Supabase dashboard.

## Known limits

- Your AWS account's region is probably N. California (`us-west-1`), while Supabase is in N. Virginia. Each database query crosses the country, which adds a little time to every answer.
- One server means no redundancy. If it goes down, the app is down until it restarts. Your data is safe in Supabase.
- The app still has no per-user limits: one run at a time, a maximum question length, a request size cap. Invite-only access makes this acceptable for a trusted pilot.
- No password reset or change-password screen. You set passwords in Supabase.
