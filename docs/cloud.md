# Deploying to AWS

> **Current plan (2026-12-05):** [deploy-ec2.md](deploy-ec2.md), a single EC2 server, invite-only. This ECS + Amplify guide is kept as the alternative.

A step-by-step guide to putting Document Copilot on AWS for the first time. It assumes you have never deployed anything to the cloud. Work through it in order, because later steps use values from earlier ones.

Commands are for **PowerShell**, run from the repo root. Allow an afternoon. Checked against AWS docs on 2026-11-04, but nothing here has been run yet, and consoles change, so button names may differ slightly.

## The plan

Your app has three parts today. Only two of them move.

| Part | Today | On AWS | What that means |
| ---- | ----- | ------ | --------------- |
| Backend (FastAPI) | Runs on your PC | **ECS Express Mode** | AWS runs your code in a container, 24/7, at a public HTTPS address |
| Frontend (React) | Runs on your PC | **Amplify Hosting** | AWS serves your built files to browsers |
| Database and login | Supabase | **Stays on Supabase** | No data moves. Your 25 filings and 4,365 chunks stay where they are |

```text
Browser ──> Amplify (React files)
   │
   └──────> Load balancer ──> Your container ──> Supabase
            (HTTPS, from ECS)  (FastAPI)     └──> OpenAI
```

**Why not App Runner?** Most older tutorials use it, but AWS [closed it to new customers](https://docs.aws.amazon.com/apprunner/latest/dg/apprunner-availability-change.html) on 2026-04-30 and points people to ECS Express Mode.

**Why `us-east-1`?** Your Supabase database is there. Keeping the backend in the same region makes every search faster.

### Words you will see

| Word | Meaning |
| ---- | ------- |
| **Docker image** | Your app and everything it needs, packed into one file |
| **Container** | A running copy of an image |
| **ECR** | AWS's storage for your Docker images |
| **ECS / Fargate** | The AWS services that run containers without you managing a server |
| **Load balancer (ALB)** | The public front door. It handles HTTPS and passes requests to your container |
| **IAM** | AWS's permissions system. A *role* is a set of permissions given to a service |
| **Region** | Which AWS data centers you use. Use `us-east-1` for everything here |
| **ARN** | The full ID of an AWS resource, starting `arn:aws:` |

### What it costs

About **$60 to $70 a month**, and it runs whether anyone uses it or not:

| Item | Monthly |
| ---- | ------- |
| Container (1 vCPU, 2 GB, always on) | ~$36 |
| Load balancer | ~$17 |
| Public IP addresses (about 3) | ~$11 |
| Secrets, image storage, logs, Amplify | ~$2 |

New accounts get $100 in credits, plus up to $100 more for completing activities. OpenAI and Supabase bills are separate.

## Step 1: Secure your AWS account

**Why:** an AWS account is attached to your credit card. A stolen login can run up thousands of dollars.

1. Sign up at [aws.amazon.com](https://aws.amazon.com/).
2. **Choose the Paid plan.** You still get the credits. The [Free plan closes your account](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html) when credits run out or after six months, which at this cost is about two to three months, and your site would go down with it. It also only covers selected services.
3. Add multi-factor authentication (MFA) to the root user: click your account name (top right) → **Security credentials** → **Assign MFA device**. Use an authenticator app.
4. Create a day-to-day user, because the root user should almost never be used:
   - Go to **IAM** → **Users** → **Create user**, and name it `admin`.
   - Tick **Provide user access to the AWS Management Console**. If asked, choose **I want to create an IAM user**.
   - Choose **Attach policies directly** and select `AdministratorAccess`.
5. Sign out, sign in as `admin` using the sign-in link IAM gave you, and add MFA to this user too.
6. In the console's top-right corner, set the region to **US East (N. Virginia)**. If resources ever seem to vanish, check this first.

## Step 2: Set a budget alert

**Why:** this emails you before a bill surprises you. It warns you but does not stop spending.

1. Go to **Billing and Cost Management** → **Budgets** → **Create budget**.
2. Choose **Monthly cost budget**, set **$75**, and enter your email.

## Step 3: Install and connect your tools

The AWS CLI is already installed (2.39.3). You need Docker:

```powershell
winget install Docker.DockerDesktop
```

Restart if asked, open Docker Desktop, and wait until it says it is running. Then connect the CLI to your account:

```powershell
aws login
aws configure set region us-east-1
aws sts get-caller-identity
```

`aws login` opens a browser, so sign in as `admin`. The last command should print your account number. Save it, because you need it below. The login lasts up to 12 hours, so run `aws login` again if commands start failing with `ExpiredToken`.

Set these in your PowerShell window. Run them again if you open a new window:

```powershell
$account = "123456789012"   # your account number
$registry = "$account.dkr.ecr.us-east-1.amazonaws.com"
```

## Step 4: Commit your work

**Why:** each deploy is labeled with a git commit, so you can always tell what is running. You have uncommitted changes, and without a commit the label won't match the code.

```powershell
git add -A
git commit -m "Your message"
```

You don't need GitHub for this guide. The repo has no remote, so everything deploys from your PC.

## Step 5: Package the backend

**Why:** Railway would have built the app for you. On AWS you make the Docker image yourself.

Create `backend/Dockerfile`:

```dockerfile
FROM python:3.14-slim
RUN pip install --no-cache-dir uv
WORKDIR /srv
COPY pyproject.toml uv.lock ./
COPY app ./app
RUN uv sync --frozen --no-dev
USER nobody
CMD [".venv/bin/uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--timeout-keep-alive", "400"]
```

What the less obvious lines do:

- `--no-dev` leaves out `docling` and the test tools, so the image stays small.
- `--host 0.0.0.0` lets traffic reach the app from outside the container.
- `--timeout-keep-alive 400` must stay longer than the load balancer timeout in Step 9. [AWS warns](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/edit-load-balancer-attributes.html) that a shorter app timeout causes random 502 errors. Uvicorn's default is 5 seconds.
- `USER nobody` means that if someone breaks in, they don't have root inside the container.

Create `backend/.dockerignore`:

```text
.env
.venv
**/__pycache__
.pytest_cache
.ruff_cache
tests
```

**This file matters.** It keeps your real `.env` and its keys out of the image.

Build the image and test it on your PC:

```powershell
docker build --platform linux/amd64 -t document-copilot-api:test backend
docker run --rm -p 8000:8000 --env-file backend/.env document-copilot-api:test
```

In a second window:

```powershell
curl.exe http://localhost:8000/health
```

You should see `{"status":"ok"}`. Press `Ctrl+C` in the first window to stop it. If this fails, fix it here, because problems are much harder to debug on AWS. If a value in `backend/.env` has quotes around it, remove them, because Docker keeps them as part of the value.

## Step 6: Store your secrets in AWS

**Why:** your real keys must never sit in the image or in git. Secrets Manager stores them, and AWS hands them to the container when it starts.

1. Go to **Secrets Manager** → **Store a new secret** → **Other type of secret**.
2. Add three rows, copying the values from `backend/.env`. Paste `DATABASE_URL` **without the quotes** around it in `.env`, or the app fails at startup with "Could not parse SQLAlchemy URL":

   | Key | Value |
   | --- | ----- |
   | `SUPABASE_SERVICE_ROLE_KEY` | from `.env` |
   | `DATABASE_URL` | from `.env` |
   | `OPENAI_API_KEY` | from `.env` |

3. Name it `document-copilot/prod`, leave rotation off, and save.
4. Open the secret and copy its **Secret ARN**. It ends in six random characters.

Keep `DATABASE_URL` exactly as it is. You already use the Supabase session pooler (`aws-0-us-east-1.pooler.supabase.com:5432`), which is the right one for AWS. The direct `db.<ref>.supabase.co` address is [IPv6-only by default](https://supabase.com/docs/guides/database/connecting-to-postgres) and would not connect from this setup, even though `backend/README.md` and `backend/.env.example` recommend it.

## Step 7: Create the permissions

**Why:** AWS services can do nothing by default, so you have to grant access. ECS needs two roles: one to pull your image, read the secret and write logs, and one to create the load balancer and networking.

Create a `backend/deploy/` folder with these three files. They contain no secrets, so they are safe to commit.

`backend/deploy/task-trust.json`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Principal": { "Service": "ecs-tasks.amazonaws.com" }, "Action": "sts:AssumeRole" }
  ]
}
```

`backend/deploy/infra-trust.json`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Principal": { "Service": "ecs.amazonaws.com" }, "Action": "sts:AssumeRole" }
  ]
}
```

`backend/deploy/read-secret.json`, using your Secret ARN from Step 6:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "secretsmanager:GetSecretValue", "Resource": "YOUR_SECRET_ARN" }
  ]
}
```

Then run:

```powershell
aws iam create-role --role-name ecsTaskExecutionRole --assume-role-policy-document file://backend/deploy/task-trust.json
aws iam attach-role-policy --role-name ecsTaskExecutionRole --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy
aws iam put-role-policy --role-name ecsTaskExecutionRole --policy-name read-document-copilot-secret --policy-document file://backend/deploy/read-secret.json

aws iam create-role --role-name ecsInfrastructureRoleForExpressServices --assume-role-policy-document file://backend/deploy/infra-trust.json
aws iam attach-role-policy --role-name ecsInfrastructureRoleForExpressServices --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSInfrastructureRoleforExpressGatewayServices
```

## Step 8: Upload the image and start the backend

**Do Step 12 (lock it down) before this step.** The backend is public as soon as this step finishes, and with sign-ups open anyone could create an account and spend your OpenAI money.

Create a place for images and upload this one:

```powershell
aws ecr create-repository --repository-name document-copilot-api
aws ecr get-login-password | docker login --username AWS --password-stdin $registry

$tag = git rev-parse --short HEAD
docker build --platform linux/amd64 -t "$registry/document-copilot-api:$tag" backend
docker push "$registry/document-copilot-api:$tag"
echo $tag
```

Create `backend/deploy/container.json`. Fill in your account number, the tag printed above, your Supabase URL and anon key, and your Secret ARN in all three places. Keep the `:KEY::` ending on each one, because it picks one value out of the secret.

```json
{
  "image": "ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/document-copilot-api:TAG",
  "containerPort": 8000,
  "environment": [
    { "name": "SUPABASE_URL", "value": "https://your-project-ref.supabase.co" },
    { "name": "SUPABASE_ANON_KEY", "value": "your-anon-key" },
    { "name": "ALLOWED_ORIGINS", "value": "http://localhost:5173" }
  ],
  "secrets": [
    { "name": "SUPABASE_SERVICE_ROLE_KEY", "valueFrom": "YOUR_SECRET_ARN:SUPABASE_SERVICE_ROLE_KEY::" },
    { "name": "DATABASE_URL", "valueFrom": "YOUR_SECRET_ARN:DATABASE_URL::" },
    { "name": "OPENAI_API_KEY", "valueFrom": "YOUR_SECRET_ARN:OPENAI_API_KEY::" }
  ]
}
```

`ALLOWED_ORIGINS` is a placeholder for now, because the frontend address doesn't exist yet. Step 11 replaces it. The anon key is meant to be public, so it doesn't need to be a secret.

Create the service:

```powershell
aws ecs create-express-gateway-service `
  --service-name document-copilot-api `
  --execution-role-arn "arn:aws:iam::${account}:role/ecsTaskExecutionRole" `
  --infrastructure-role-arn "arn:aws:iam::${account}:role/ecsInfrastructureRoleForExpressServices" `
  --primary-container file://backend/deploy/container.json `
  --health-check-path /health `
  --scaling-target minTaskCount=1,maxTaskCount=1 `
  --monitor-resources
```

If you get an "unable to assume" role error, wait a minute and run it again, because new roles take a moment to apply.

This takes around 5 to 10 minutes. It creates the container service, load balancer and HTTPS certificate. Pressing `Ctrl+C` only stops the live view, not the deployment.

`maxTaskCount=1` is deliberate. The default allows up to 20 containers. Each one can open up to 24 database connections, so extra containers could exhaust your Supabase pool and raise your bill. One is plenty for a five-analyst pilot.

Get the service ARN and your public address:

```powershell
aws ecs list-services --cluster default
$serviceArn = "PASTE_THE_ARN"
aws ecs describe-express-gateway-service --service-arn $serviceArn --query "service.activeConfigurations[0].ingressPaths[0].endpoint" --output text
```

Check it, adding `https://` if the address doesn't have it:

```powershell
curl.exe https://YOUR-BACKEND-ADDRESS/health
```

**You should see `{"status":"ok"}`. Your backend is now live on the internet.**

## Step 9: Stop long answers being cut off

**Skip this and long questions will fail.** The load balancer [closes a connection after 60 seconds of silence](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/edit-load-balancer-attributes.html). Your backend checks each answer before sending it, so it can stay silent for up to 300 seconds (`RUN_TIMEOUT_SECONDS`). A multi-company question could be cut off even though it would have succeeded.

Find the load balancer, then raise the timeout to 360 seconds, which is longer than the 300-second limit and shorter than uvicorn's 400:

```powershell
aws elbv2 describe-load-balancers --query "LoadBalancers[].[LoadBalancerName,LoadBalancerArn]" --output table
$albArn = "PASTE_THE_ARN"
aws elbv2 modify-load-balancer-attributes --load-balancer-arn $albArn --attributes "Key=idle_timeout.timeout_seconds,Value=360"
```

AWS's docs don't say whether Express Mode keeps this setting after a deploy, so the routine at the end checks it each time.

## Step 10: Deploy the frontend

**Why:** Vite copies `VITE_*` values into the JavaScript when it builds, so they can't be changed later. The backend address must be set **before** you build.

Create `frontend/.env.production`. Git already ignores it, and these values are safe for browsers:

```text
VITE_API_BASE_URL=https://YOUR-BACKEND-ADDRESS
VITE_SUPABASE_URL=https://your-project-ref.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
```

Leave off any trailing `/`. Build and zip:

```powershell
cd frontend
pnpm install
pnpm build
Compress-Archive -Path dist\* -DestinationPath ..\frontend-dist.zip -Force
cd ..
```

`dist\*` matters: the zip must hold the *contents* of `dist`, not the folder, or the site shows Access Denied. Don't commit the zip.

Then upload it:

1. Open **AWS Amplify** → **Create new app** → **Deploy without Git** → **Next**.
2. Set the app name to `document-copilot` and the branch to `production`.
3. Choose **Drag and drop**, select `frontend-dist.zip`, and click **Save and deploy**.
4. When it finishes, copy the address. It looks like `https://production.abc123.amplifyapp.com`.

Add one rule so refreshing a page such as `/login` works. Only `index.html` really exists, and React handles the routes. Go to **Hosting** → **Rewrites and redirects** → **Manage redirects** and add:

| Field | Value |
| ----- | ----- |
| Source address | `</^[^.]+$\|\.(?!(css\|gif\|ico\|jpg\|js\|png\|txt\|svg\|woff\|woff2\|ttf\|map\|json\|webp)$)([^.]+$)/>` |
| Target address | `/index.html` |
| Type | `200 (Rewrite)` |

The source is shown with `\|` so this table renders. Type each one as a plain `|`.

## Step 11: Connect the pieces

**Why:** browsers block a site from calling a different address unless that address allows it. This is called CORS. Your backend only allows `localhost` until you add the Amplify address.

In `backend/deploy/container.json`, set `ALLOWED_ORIGINS`. Keep localhost if you still want local development against this backend, and leave off any trailing `/`:

```json
{ "name": "ALLOWED_ORIGINS", "value": "https://production.abc123.amplifyapp.com,http://localhost:5173" }
```

Apply it:

```powershell
aws ecs update-express-gateway-service --service-arn $serviceArn --primary-container file://backend/deploy/container.json --monitor-resources
```

Then tell Supabase about the new address, so its email links go to the right place. In Supabase, open **Authentication** → **URL Configuration**:

- Set **Site URL** to your Amplify address.
- Under **Redirect URLs**, add `https://production.abc123.amplifyapp.com/**`, and keep your localhost entry.

## Step 12: Lock it down before sharing

**Do this before anyone else gets the address.** Your site is public now. Local development uses the same Supabase project, so its open sign-ups apply to the live site too, and anyone who finds the address could create an account and spend your OpenAI money.

1. In Supabase, go to **Authentication** and turn off **Allow new users to sign up**.
2. Turn **Confirm email** back on.
3. Add each analyst from **Authentication** → **Users**, starting with yourself.
4. In OpenAI's dashboard, set a monthly budget limit on your project. Nothing in the app caps total spend.

This replaces the sign-up restriction in [todos.md](todos.md) section 9 for now.

## Step 13: Test it for real

Open your Amplify address and check each one:

- [ ] You can log in.
- [ ] A simple question streams back an answer.
- [ ] A citation opens.
- [ ] A hard multi-company question from [client-brief.md](client-brief.md) finishes, even if it takes over a minute. This proves Step 9.
- [ ] Refreshing on `/login` doesn't show a 404. This proves the rewrite rule.
- [ ] Your chat is still there after logging out and back in.
- [ ] `curl.exe https://YOUR-BACKEND-ADDRESS/threads` returns 401. This proves the API requires a login.
- [ ] `curl.exe -I http://YOUR-BACKEND-ADDRESS/health` (plain `http`) either redirects to `https://` or fails to connect. If it returns `200`, traffic can travel unencrypted: add an HTTP→HTTPS redirect on the load balancer's port 80 listener.
- [ ] In the browser's developer console on the Amplify site, there are no "Content Security Policy" errors after logging in and asking a question.

## When something goes wrong

Check the logs first. Find them under **ECS** → **Clusters** → **default** → your service → **Logs**.

| What you see | Likely cause | Fix |
| ------------ | ------------ | --- |
| Deployment keeps restarting or rolls back | The app crashes on startup, often a missing or wrong value | Read the logs. A config error names the missing setting |
| `ResourceInitializationError` mentioning secrets | The role can't read the secret | Check the ARN in `read-secret.json` and rerun `put-role-policy` |
| Browser shows a CORS error or "Can't reach the server" | `ALLOWED_ORIGINS` doesn't match exactly | Compare it with the address bar. There should be no trailing `/` |
| Short answers work, long ones die after about 60s | The Step 9 setting is missing or was reset | Run the check in the routine below |
| Occasional 502 errors | Keep-alive timeout is too short | Confirm `--timeout-keep-alive 400` is in the running image |
| `MaxClientsInSessionMode` in the logs | Too many database connections | Compare Pool Size in Supabase's database settings with the 24 the app can open, and raise it |
| Amplify shows Access Denied | Zip contains the `dist` folder | Rezip with `dist\*` |
| `ExpiredToken` from the CLI | Your login expired | Run `aws login` |
| Everything fails after a week of no use | Free Supabase projects pause when idle | Restore the project from the Supabase dashboard |

## Your routine for future updates

**Backend change:**

```powershell
# Reset these in a new window: $account, $registry, $serviceArn, $albArn
git add -A; git commit -m "Your message"
aws ecr get-login-password | docker login --username AWS --password-stdin $registry
$tag = git rev-parse --short HEAD
docker build --platform linux/amd64 -t "$registry/document-copilot-api:$tag" backend
docker push "$registry/document-copilot-api:$tag"
# Put the new tag in backend/deploy/container.json, then:
aws ecs update-express-gateway-service --service-arn $serviceArn --primary-container file://backend/deploy/container.json --monitor-resources
aws elbv2 describe-load-balancer-attributes --load-balancer-arn $albArn --query "Attributes[?Key=='idle_timeout.timeout_seconds']"
```

The last line should show 360. If it doesn't, rerun Step 9.

**Frontend change:** rebuild and rezip as in Step 10. In Amplify, open the app, then upload the zip with **Deploy updates**.

**Database change:** run `uv run alembic upgrade head` from `backend/` on your PC, before deploying code that needs it. Your PC and AWS use the same database, so this affects the live app immediately.

**Changing a secret:** update it in Secrets Manager, then restart the container so it picks up the new value:

```powershell
aws ecs update-service --cluster default --service document-copilot-api --force-new-deployment
```

## Turning it all off

Billing continues until you delete these. Deleting cannot be undone, but your Supabase data is not affected.

```powershell
aws ecs delete-express-gateway-service --service-arn $serviceArn --monitor-resources
aws ecr delete-repository --repository-name document-copilot-api --force
```

Then delete the Amplify app in its console and the secret in Secrets Manager. Check **Billing** a day later to confirm charges have stopped.

## Later, not now

These can wait until the pilot needs them:

- A custom domain instead of the AWS addresses.
- Automatic deploys from GitHub. This needs a GitHub repo first.
- Sending small progress messages during long answers, so the 360-second timeout is no longer needed. The "live statuses" work in [status.md](status.md) would cover this.

Once deployed, these docs still say Railway and should be updated: [README.md](../README.md), [AGENTS.md](../AGENTS.md), [architecture.md](architecture.md) and [todos.md](todos.md) section 10.
