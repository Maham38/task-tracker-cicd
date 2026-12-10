# Task Tracker – Jenkins CI/CD on AWS EC2 (CSC336 Assignment 3) webhook

A small Flask web app that saves tasks in **MySQL**. Jenkins lints, builds, deploys
(app + DB in separate Docker containers), runs containerized Selenium tests, and emails
the JUnit report.

```
task-tracker-cicd/
├── Jenkinsfile               # declarative pipeline (Stages 1–5)
├── .flake8                   # lint config
├── app/
│   ├── app.py                # Flask app (MySQL via PyMySQL)
│   ├── templates/index.html
│   ├── requirements.txt
│   └── Dockerfile            # app image
└── tests/
    ├── test_task_tracker.py  # 3 Selenium test cases
    ├── requirements.txt
    └── Dockerfile            # Selenium image (Chromium + ChromeDriver + pytest)
```

## 1. Launch the EC2 instance
- Ubuntu 24.04, **t2.medium** or larger (t2.micro runs out of memory with Jenkins + MySQL + Chromium), 20 GB disk.
- Security group inbound: **22** (SSH), **8080** (Jenkins), **5000** (app).

## 2. Install Java, Jenkins and Docker
```bash
sudo apt update && sudo apt install -y fontconfig openjdk-21-jre curl
sudo wget -O /etc/apt/keyrings/jenkins-keyring.asc https://pkg.jenkins.io/debian-stable/jenkins.io-2023.key
echo "deb [signed-by=/etc/apt/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian-stable binary/" \
  | sudo tee /etc/apt/sources.list.d/jenkins.list > /dev/null
sudo apt update && sudo apt install -y jenkins
sudo apt install -y docker.io
sudo usermod -aG docker jenkins
sudo systemctl enable --now docker
sudo systemctl restart jenkins
sudo cat /var/lib/jenkins/secrets/initialAdminPassword
```
(If the Jenkins key step fails, copy the current commands from https://www.jenkins.io/doc/book/installing/linux/.)

Open `http://<EC2-PUBLIC-IP>:8080`, paste the password, install suggested plugins.

## 3. Plugins (Manage Jenkins → Plugins)
Git, Pipeline, **Docker Pipeline**, **GitHub**, **Email Extension**, JUnit.

## 4. Email setup (Gmail)
1. Google account → enable 2-Step Verification → create an **App Password**.
2. Manage Jenkins → System → **Extended E-mail Notification**: SMTP server `smtp.gmail.com`,
   port `465`, Advanced → add credentials (Gmail + app password), tick **Use SSL**.
3. Also set **System Admin e-mail address** to your Gmail.

## 5. Push code to GitHub
Edit `REPO_URL` and `EMAIL_TO` at the top of the `Jenkinsfile`, then:
```bash
git init && git add . && git commit -m "Task Tracker CI/CD"
git branch -M main
git remote add origin https://github.com/<your-username>/task-tracker-cicd.git
git push -u origin main
```

## 6. Create the pipeline job
New Item → *Pipeline* → name `task-tracker-pipeline`:
- Build Triggers: tick **GitHub hook trigger for GITScm polling**
- Pipeline: *Pipeline script from SCM* → Git → repo URL → branch `*/main` → Script Path `Jenkinsfile`
- Click **Build Now** once (this registers the trigger).

## 7. GitHub webhook
Repo → Settings → Webhooks → Add webhook:
- Payload URL: `http://<EC2-PUBLIC-IP>:8080/github-webhook/` (keep the trailing slash)
- Content type: `application/json`, event: *Just the push event*

Push any change and the pipeline starts by itself.

## 8. What each stage does
| Stage | What happens |
|---|---|
| 1 Linting | `git` checkout; flake8 in a `python:3.11-slim` container; full report archived as `lint-report.txt`; build fails only on syntax errors / undefined names |
| 2 Build | installs app + test dependencies in a venv, compiles all modules, import check |
| 3 Deployment | builds `task-tracker-app` image; runs `mysql:8.0` (`task-db`) and the app (`task-app`) on network `task-net`; app reaches DB by container name; `/health` on port 5000 proves app ↔ DB |
| 4 Selenium | builds `task-tracker-selenium` image; runs 3 tests against `http://task-app:5000`; writes `reports/report.xml` (JUnit); published + archived |
| 5 Email | `post { always }` → email with build number, status, build URL, `report.xml` attached (success and failure) |

Selenium test cases: **TC1** home page loads, **TC2** add task and verify it persists after reload (DB), **TC3** delete task.

## 9. Screenshots to take for the report
EC2 instance + security group · Jenkins dashboard · installed plugins · email config · job config (trigger + SCM) · GitHub webhook (green tick) · a run triggered by push (“Started by GitHub push”) · Stage View with all 5 stages green · console output for each stage · `lint-report.txt` artifact · `docker ps` showing `task-app` and `task-db` · app in browser at `http://<EC2-IP>:5000` · `/health` output · Test Result page (3 passed) · archived `report.xml` · received email with attachment · a deliberately failed build and its failure email.

To show a failure email: change an assertion in `tests/test_task_tracker.py` (e.g. expect title “Wrong Title”), push, screenshot, then revert.

## Troubleshooting
- `permission denied … docker.sock` → `sudo usermod -aG docker jenkins && sudo systemctl restart jenkins`
- Port 5000 busy → `docker rm -f task-app`
- Webhook 403/timeouts → check port 8080 is open and the URL ends with `/github-webhook/`
- No email → check app password, SSL ticked, look at end of console log
