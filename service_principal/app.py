from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager, create_access_token, jwt_required
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import requests

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///news.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = 'super-secret-key-change-in-prod'

db = SQLAlchemy(app)
jwt = JWTManager(app)

class News(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    url = db.Column(db.String(500), unique=True, nullable=False)
    title = db.Column(db.String(200))
    verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)

VERIFICATION_SERVICE_URL = 'http://localhost:5001/api/verify'

with app.app_context():
    db.create_all()
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', password_hash=generate_password_hash('admin123'))
        db.session.add(admin)
        db.session.commit()
        print("✅ Utilisateur test: admin/admin123")

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    user = User.query.filter_by(username=username).first()
    if user and check_password_hash(user.password_hash, password):
        token = create_access_token(identity=username)
        return jsonify({'access_token': token})
    return jsonify({'message': 'Identifiants invalides'}), 401

@app.route('/api/news', methods=['POST'])
@jwt_required()
def add_news():
    data = request.get_json()
    url = data['url']
    
    
    result = verify_news_url(url)
    
    news = News(url=url, title=result.get('title', ''), verified=result.get('is_verified', False))
    db.session.add(news)
    db.session.commit()
    
    return jsonify({
        'id': news.id,
        'url': news.url,
        'verified': news.verified,
        'title': news.title
    }), 201

@app.route('/api/news', methods=['GET'])
@jwt_required()
def get_news():
    news = News.query.all()
    return jsonify([{
        'id': n.id, 'url': n.url, 'verified': n.verified, 'title': n.title
    } for n in news])

def verify_news_url(url):
    return {'is_verified': True, 'title': f'Article: {url}'}

if __name__ == '__main__':
    app.run(debug=True, port=5000)
