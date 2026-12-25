# ReviewSentry

## Run locally
1. `pip install -r requirements.txt`
2. `mysql -u root -p < schema.sql` (on Windows use Command Prompt or MySQL Workbench)
3. `python train.py`
4. Set your MySQL password: `set DB_PASSWORD=yourpass` (Windows) or `export DB_PASSWORD=yourpass`. Set `DB_HOST`, `DB_PORT`, `DB_USER`, and `DB_NAME` too if your local MySQL settings differ.
5. `python app.py`, then open http://127.0.0.1:5000

## Deploy on Railway
1. Push this project to a GitHub repository and create a Railway project from that repository.
2. Add a MySQL service to the Railway project. In the app service's Variables, reference its `MYSQLHOST`, `MYSQLPORT`, `MYSQLUSER`, `MYSQLPASSWORD`, and `MYSQLDATABASE` variables (or set the equivalent `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, and `DB_NAME` values).
3. Set `SECRET_KEY` to a long, random value. For example, generate one locally with `python -c "import secrets; print(secrets.token_hex(32))"` and add the output in Railway's Variables; do not commit it.
4. Initialize the database by connecting to the Railway MySQL service with Railway's CLI and running `schema.sql`.
5. In the app service's Settings, generate a public domain. Railway deploys the app using the included `Procfile`; the generated `*.up.railway.app` URL is the public website link.

The app uses the `MYSQL*` variables supplied by Railway when `DB_*` overrides are not set. Keep the database and app services in the same Railway project so the private MySQL hostname is reachable.

## Make yourself admin
Register in the app, then run in MySQL:
`UPDATE reviewsentry.users SET role='admin' WHERE email='you@example.com';`
Log out and log in again.

## Better model
`sample_reviews.csv` has only 20 made-up rows, for checking that the app runs. Its scores mean nothing.
For the report, download the "Fake Reviews Dataset" (columns text_, label CG/OR) from Kaggle and run
`python train.py "fake reviews dataset.csv"`.
In that dataset the fakes (CG) are computer-generated, so say this as a limitation: it may miss paid reviews written by people.
