# Dev Assessment - Webhook Receiver

Please use this repository for constructing the Flask webhook receiver.

*******************

## Setup

* Create a new virtual environment

```bash
pip install virtualenv
```

* Create the virtual env

```bash
virtualenv venv
```

* Activate the virtual env

```bash
source venv/bin/activate
```

* Install requirements

```bash
pip install -r requirements.txt
```

* Set your MongoDB connection string in a `.env` file (see `.env.example` for reference).

* Run the Flask application (In production, please use Gunicorn)

```bash
python app.py
```

* The webhook endpoint is at:

```bash
POST http://127.0.0.1:5000/webhook
```

The UI polls MongoDB every 15 seconds and displays Push, Pull Request, and Merge events from the linked action-repo.

*******************
