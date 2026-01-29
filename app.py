from flask import Flask, request, jsonify, render_template
from pymongo import MongoClient
from datetime import datetime
from dotenv import load_dotenv
import os
import uuid

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'dev-secret-key')

# MongoDB connection
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/webhook_db')
client = MongoClient(MONGO_URI)
db = client.get_database()
events_collection = db.events


def format_timestamp(dt):
    """Format datetime to '1st April 2021 - 9:30 PM UTC' format"""
    day = dt.day
    if 4 <= day <= 20 or 24 <= day <= 30:
        suffix = "th"
    else:
        suffix = ["st", "nd", "rd"][day % 10 - 1]
    
    return dt.strftime(f"{day}{suffix} %B %Y - %I:%M %p UTC")


def parse_branch_name(ref):
    """Extract branch name from refs/heads/branch_name format"""
    if ref and ref.startswith('refs/heads/'):
        return ref.replace('refs/heads/', '')
    return ref


@app.route('/')
def index():
    """Serve the main UI page"""
    return render_template('index.html')


@app.route('/webhook', methods=['POST'])
def webhook():
    """
    Receive GitHub webhook events and store them in MongoDB.
    Handles: push, pull_request (opened), pull_request (merged)
    """
    # Get the event type from GitHub headers
    event_type = request.headers.get('X-GitHub-Event', '')
    payload = request.json
    
    if not payload:
        return jsonify({'error': 'No payload received'}), 400
    
    event_data = None
    timestamp = datetime.utcnow()
    
    if event_type == 'push':
        # Handle push event
        author = payload.get('pusher', {}).get('name', 'Unknown')
        to_branch = parse_branch_name(payload.get('ref', ''))
        
        event_data = {
            'request_id': str(uuid.uuid4()),
            'author': author,
            'action': 'PUSH',
            'from_branch': None,
            'to_branch': to_branch,
            'timestamp': timestamp
        }
        
    elif event_type == 'pull_request':
        # Handle pull request events
        action = payload.get('action', '')
        pr = payload.get('pull_request', {})
        author = pr.get('user', {}).get('login', 'Unknown')
        from_branch = pr.get('head', {}).get('ref', '')
        to_branch = pr.get('base', {}).get('ref', '')
        
        if action == 'opened':
            # New pull request opened
            event_data = {
                'request_id': str(uuid.uuid4()),
                'author': author,
                'action': 'PULL_REQUEST',
                'from_branch': from_branch,
                'to_branch': to_branch,
                'timestamp': timestamp
            }
            
        elif action == 'closed' and pr.get('merged', False):
            # Pull request was merged
            # Use the user who merged, not who opened
            merged_by = pr.get('merged_by', {}).get('login', author)
            event_data = {
                'request_id': str(uuid.uuid4()),
                'author': merged_by,
                'action': 'MERGE',
                'from_branch': from_branch,
                'to_branch': to_branch,
                'timestamp': timestamp
            }
    
    elif event_type == 'ping':
        # GitHub sends a ping event when webhook is first set up
        return jsonify({'message': 'Webhook received successfully!'}), 200
    
    if event_data:
        # Store in MongoDB
        events_collection.insert_one(event_data)
        return jsonify({'message': 'Event stored successfully', 'event': event_data['action']}), 200
    
    return jsonify({'message': 'Event type not handled', 'type': event_type}), 200


@app.route('/api/events', methods=['GET'])
def get_events():
    """
    Return all events from MongoDB, sorted by timestamp (newest first).
    Used by the UI for polling.
    """
    events = list(events_collection.find({}, {'_id': 0}).sort('timestamp', -1))
    
    # Format timestamps for display
    for event in events:
        if isinstance(event.get('timestamp'), datetime):
            event['timestamp'] = format_timestamp(event['timestamp'])
    
    return jsonify(events)


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy'}), 200


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
