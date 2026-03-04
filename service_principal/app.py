from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager, create_access_token, jwt_required
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import requests

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///pieces.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = 'super-secret-key-change-in-prod'

db = SQLAlchemy(app)
jwt = JWTManager(app)

class Piece(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(50), unique=True, nullable=False)
    nom = db.Column(db.String(100))
    quantite_totale = db.Column(db.Integer, default=0)
    quantite_utilisee = db.Column(db.Integer, default=0)
    disponible = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    @property
    def disponible(self):
        return self.quantite_totale - self.quantite_utilisee

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)

COLLECTION_SERVICE_URL = 'http://localhost:5001/api/pieces/utilisees'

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

@app.route('/api/pieces', methods=['POST'])
@jwt_required()
def add_piece():
    data = request.get_json()
    ref = data['reference']
    nom = data.get('nom', '')
    quantite = data['quantite_totale']

    utilisees = get_pieces_utilisees(ref)
    
    piece = Piece(
        reference=ref,
        nom=nom,
        quantite_totale=quantite,
        quantite_utilisee=utilisees.get(ref, 0)
    )
    db.session.add(piece)
    db.session.commit()
    
    return jsonify({
        'id': piece.id,
        'reference': piece.reference,
        'nom': piece.nom,
        'disponible': piece.disponible
    }), 201

@app.route('/api/pieces', methods=['GET'])
@jwt_required()
def get_pieces_disponibles():
    pieces = Piece.query.all()
    return jsonify([{
        'id': p.id,
        'reference': p.reference,
        'nom': p.nom,
        'quantite_totale': p.quantite_totale,
        'quantite_utilisee': p.quantite_utilisee,
        'disponible': p.disponible
    } for p in pieces])

@app.route('/api/pieces/disponibles', methods=['GET'])
def get_pieces_publiques():
    pieces = Piece.query.filter(Piece.disponible > 0).all()
    return jsonify([{
        'reference': p.reference,
        'nom': p.nom,
        'disponible': p.disponible
    } for p in pieces])

def get_pieces_utilisees(reference):
    try:
        headers = {'Authorization': 'Bearer service-token'}
        response = requests.post(
            COLLECTION_SERVICE_URL,
            json={'reference': reference},
            headers=headers,
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            return {data['reference']: data['quantite']}
        return {}
    except:
        return {}

if __name__ == '__main__':
    app.run(debug=True, port=5000)
