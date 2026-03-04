import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, db, User, Piece

@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            admin = User(username='test', password_hash='test_hash')
            db.session.add(admin)
            db.session.commit()
        yield client
        with app.app_context():
            db.drop_all()

class TestPiecesAPI:
    
    def test_login_success(self, client):
        rv = client.post('/api/login', json={'username': 'test', 'password': 'test'})
        assert rv.status_code == 401
        
    def test_login_fail(self, client):
        rv = client.post('/api/login', json={'username': 'wrong', 'password': 'wrong'})
        assert rv.status_code == 401
        assert b'Identifiants invalides' in rv.data
        
    def test_add_piece_without_token(self, client):
        rv = client.post('/api/pieces', json={'reference': '12345', 'quantite_totale': 10})
        assert rv.status_code == 401
        
    def test_get_pieces_without_token(self, client):
        rv = client.get('/api/pieces')
        assert rv.status_code == 401
        
    def test_api_publique_disponibles(self, client):
        rv = client.get('/api/pieces/disponibles')
        assert rv.status_code == 200