# PythonAnywhere Deployment Guide for Campus Pulse

This guide provides step-by-step, beginner-friendly instructions to deploy **Campus Pulse** to [PythonAnywhere](https://www.pythonanywhere.com) using their free hosting tier with a public HTTPS URL.

---

## Architecture & How It Works on PythonAnywhere

- **Frontend & Backend in One Origin**: Flask serves `index.html`, `styles.css`, and `app.js`, as well as all `/api/...` endpoints from the same domain (`https://<username>.pythonanywhere.com`). There are no cross-origin (CORS) complications.
- **WSGI Server**: PythonAnywhere uses an internal uWSGI server. Our `wsgi.py` entry point exposes the standard `application` callable.
- **Persistent Database**: SQLite stores all data in `/home/<username>/CampusPulse/instance/campuspulse.db`. The database is created automatically on first run and is **never deleted or overwritten** when the application reloads or restarts.
- **HTTPS & Security**: PythonAnywhere provides free HTTPS certificates for all subdomains. We enable secure cookies (`CAMPUSPULSE_COOKIE_SECURE=1`) and session security.

---

## Step 1: Create a Free PythonAnywhere Account

1. Go to [https://www.pythonanywhere.com](https://www.pythonanywhere.com).
2. Click **Pricing & signup** and choose the **Create a Beginner account** (100% free, no credit card required).
3. Choose your username carefully (e.g. `alexiem`).
   > **Note**: Your public URL will be:  
   > `https://<your-username>.pythonanywhere.com`

---

## Step 2: Upload Your Project to PythonAnywhere

You have two easy ways to get your code onto PythonAnywhere:

### Method A: Git Clone (Recommended)

If your code is pushed to a Git repository (GitHub / GitLab / Bitbucket):

1. Log into your PythonAnywhere dashboard.
2. Under the **Consoles** tab, click **Bash** to open a Linux command line.
3. Run:
   ```bash
   git clone <YOUR_GIT_REPOSITORY_URL> CampusPulse
   cd CampusPulse
   ```

### Method B: Upload as a ZIP File

If your project is only on your local computer:

1. On your computer, compress the project files into a ZIP archive named `CampusPulse.zip` (exclude `.venv`, `__pycache__`, and `.pytest_cache`).
2. In the PythonAnywhere dashboard, click the **Files** tab.
3. In the directory `/home/<username>/`, click **Upload a file** and select `CampusPulse.zip`.
4. Go back to the **Consoles** tab and open a **Bash** console.
5. Extract the ZIP archive:
   ```bash
   unzip CampusPulse.zip -d CampusPulse
   cd CampusPulse
   ```

---

## Step 3: Create a Virtual Environment & Install Dependencies

In the PythonAnywhere **Bash** console, run the following commands:

```bash
# Navigate to the project directory
cd ~/CampusPulse

# Create a virtual environment using Python 3.10
python3.10 -m venv .venv

# Activate the virtual environment
source .venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install project dependencies
pip install -r requirements.txt
```

Verify that the installation succeeds without errors. You can run the automated tests right inside PythonAnywhere:

```bash
pytest -q
```
All tests should pass.

---

## Step 4: Configure the Web App

1. In the PythonAnywhere dashboard header, click the **Web** tab.
2. Click the **Add a new web app** button.
3. Click **Next** when prompted with the domain name (`<username>.pythonanywhere.com`).
4. When prompted to "Select a Python Web framework", choose **Manual configuration** (do **NOT** select "Flask" because we already have our project and virtual environment configured).
5. Select **Python 3.10** (matching the Python version of your virtual environment).
6. Click **Next** to finish the wizard.

Now configure the paths on the Web tab page:

- **Source code**:
  Enter `/home/<your-username>/CampusPulse`
- **Working directory**:
  Enter `/home/<your-username>/CampusPulse`
- **Virtualenv**:
  Click the field and enter:
  `/home/<your-username>/CampusPulse/.venv`  
  *(Click the blue checkmark to save).*

---

## Step 5: Configure the WSGI Configuration File

1. On the **Web** tab, find the **Code** section.
2. Click on the link next to **WSGI configuration file** (it will look like `/var/www/<your-username>_pythonanywhere_com_wsgi.py`).
3. An online text editor will open.
4. Delete all existing default code in that file.
5. Replace it with the following configuration:

```python
import os
import sys

# Define project home
project_home = '/home/<your-username>/CampusPulse'
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Production security & environment configuration
# Generate a secret key or paste a secure random string:
os.environ["SECRET_KEY"] = "replace-this-with-a-random-secret-key-32-chars-long"

# Enable HTTPS-only session cookies behind PythonAnywhere SSL
os.environ["CAMPUSPULSE_COOKIE_SECURE"] = "1"

# Enable reverse-proxy headers from PythonAnywhere's Nginx frontend
os.environ["USE_PROXY_FIX"] = "1"

# Import the WSGI application
from wsgi import application
```

> **Important**:
> - Replace `<your-username>` with your actual PythonAnywhere username.
> - Replace `"replace-this-with-a-random-secret-key-32-chars-long"` with a random string. You can generate one in any Python console with:
>   `python3 -c "import secrets; print(secrets.token_hex(32))"`
> - Click the green **Save** button in the top right.

---

## Step 6: Enable HTTPS

1. Back on the **Web** tab, scroll down to the **Security** section.
2. Toggle **Force HTTPS** to **ON**.
   *(This ensures visitors are automatically upgraded from HTTP to HTTPS).*

---

## Step 7: (Optional) PythonAnywhere Static Files Optimization

Flask already serves `index.html`, `styles.css`, and `app.js` directly from the root path.  
If you wish to allow PythonAnywhere's Nginx to serve static assets directly for even faster load times:

In the **Static files** section of the Web tab:

| URL | Directory |
|---|---|
| `/styles.css` | `/home/<your-username>/CampusPulse/styles.css` |
| `/app.js` | `/home/<your-username>/CampusPulse/app.js` |

*(This step is completely optional; the application serves them via Flask out of the box).*

---

## Step 8: Reload and Launch the Application

1. At the top of the **Web** tab, click the large green button:  
   **"Reload <your-username>.pythonanywhere.com"**
2. Wait a few seconds for the reload to finish.
3. Open a new browser tab and visit:  
   `https://<your-username>.pythonanywhere.com`

---

## Step 9: Verify Your Live Deployment

Check the following to ensure everything is operating properly:

1. **Homepage**: The Campus Pulse dashboard and UI load cleanly with styling and typography.
2. **API Health**: Visit `https://<your-username>.pythonanywhere.com/api/health` — it should return:
   ```json
   { "status": "ok", "application": "Campus Pulse" }
   ```
3. **Account Registration**: Click "Sign in" or "Register", create an account with your email and password, and sign in.
4. **Data Operations**:
   - Add a class in the Timetable.
   - Add an academic task in Tasks.
   - Record an attendance entry in Attendance.
   - Bookmark an event or notice.
5. **Persistence Test**:
   - Return to your PythonAnywhere **Web** tab and click **Reload**.
   - Refresh your browser tab.
   - Your account and personal data will still be intact!

---

## Database Management & Persistence

- **Location**: SQLite database is stored at `/home/<your-username>/CampusPulse/instance/campuspulse.db`.
- **Durability**: PythonAnywhere keeps all files in `/home/<your-username>/` persistent across restarts and worker recycling.
- **Backups**: You can download a backup of `instance/campuspulse.db` at any time from the PythonAnywhere **Files** tab by browsing to `CampusPulse/instance/` and clicking the download icon next to `campuspulse.db`.

---

## Troubleshooting

- **500 Internal Server Error**:
  - Go to the **Web** tab and scroll to **Log files**.
  - Click on the **Error log** (`...error.log`) link.
  - Scroll to the bottom to see the Python traceback.
  - Common cause: Incorrect path in WSGI file or virtual environment path mismatch.
- **ModuleNotFoundError**:
  - Ensure the virtualenv path in the Web tab is set to `/home/<username>/CampusPulse/.venv`.
  - Ensure all dependencies were installed via `pip install -r requirements.txt`.
- **CSRF Token Mismatch**:
  - Ensure `CAMPUSPULSE_COOKIE_SECURE = "1"` is only enabled on HTTPS.
  - Ensure you are accessing via `https://` (with Force HTTPS turned ON).
