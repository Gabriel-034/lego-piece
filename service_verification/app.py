from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager, jwt_required, get_jwt_identity
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///collection.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = 'super-secret-service-key'

db = SQLAlchemy(app)
jwt = JWTManager(app)

class Modele(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    reference = db.Column(db.String(50), nullable=False)
    pieces = db.relationship('PieceModele', backref='modele')

class PieceModele(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    modele_id = db.Column(db.Integer, db.ForeignKey('modele.id'))
    reference = db.Column(db.String(50), nullable=False)
    quantite = db.Column(db.Integer, default=1)

with app.app_context():
    db.create_all()

@app.route('/api/pieces/utilisees', methods=['POST'])
@jwt_required()
def get_pieces_utilisees():
    data = request.get_json()
    reference = data.get('reference')
    
    total = db.session.query(db.func.sum(PieceModele.quantite)).\
        filter(PieceModele.reference == reference).scalar() or 0
    
    return jsonify({
        'reference': reference,
        'quantite': int(total)
    })

@app.route('/api/modeles', methods=['POST'])
@jwt_required()
def add_modele():
    data = request.get_json()
    modele = Modele(nom=data['nom'], reference=data['reference'])
    db.session.add(modele)
    db.session.commit()
    return jsonify({'id': modele.id, 'nom': modele.nom}), 201

if __name__ == '__main__':
    app.run(debug=True, port=5001)
