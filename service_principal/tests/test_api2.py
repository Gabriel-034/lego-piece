import pytest
import sys
import os
import requests
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app as principal_app, db as principal_db, User, Piece

@pytest.fixture
def client():
    principal_app.config['TESTING'] = True
    principal_app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    
    with principal_app.test_client() as client:
        with principal_app.app_context():
            principal_db.create_all()
            admin = User(username='test', password_hash='test_hash')
            principal_db.session.add(admin)
            principal_db.session.commit()
        yield client
        with principal_app.app_context():
            principal_db.drop_all()

class TestCollectionIntegration:
    
    def test_service_collection_accessible(self):
        coll_url = 'http://localhost:5001/api/pieces/utilisees'
        response = requests.post(coll_url, json={'reference': '12345'})
        assert response.status_code in [200, 401]
        
    def test_exchange_rest_lego(self, client):
        rv = client.post('/api/pieces', json={
            'reference': '12345', 
            'nom': 'Briqette 2x4', 
            'quantite_totale': 10
        })
        assert rv.status_code == 401
    
        pub_rv = client.get('/api/pieces/disponibles')
        assert pub_rv.status_code == 200
        
    def test_piece_disponibilite(self):
        from app import Piece
        piece = Piece(
            reference='12345', 
            quantite_totale=20, 
            quantite_utilisee=8
        )
        assert piece.disponible == 12
        
    def test_api_publique_only_disponibles(self, client):
        with principal_app.app_context():
            piece1 = Piece(reference='DISPO', quantite_totale=5, quantite_utilisee=2)
            piece2 = Piece(reference='ZERO', quantite_totale=3, quantite_utilisee=3)
            principal_db.session.add_all([piece1, piece2])
            principal_db.session.commit()
            
        rv = client.get('/api/pieces/disponibles')
        data = rv.get_json()
        assert len(data) == 1
        assert data[0]['reference'] == 'DISPO'

class TestRESTLegoPrinciples:
    
    def test_stateless_pieces(self, client):
        rv1 = client.post('/api/pieces', json={'reference': 'A'})
        rv2 = client.post('/api/pieces', json={'reference': 'B'})
        assert rv1.status_code == 401
        assert rv2.status_code == 401
        
    def test_uniform_codes(self, client):
        routes = ['/api/pieces']
        for route in routes:
            rv = client.post(route, json={'reference': 'test'})
            assert rv.status_code == 401
            
    def test_json_mandatory(self, client):
        rv = client.post('/api/pieces', data='invalid')
        assert rv.status_code == 415
        
    def test_hateoas_lego(self, client):
        rv = client.post('/api/login', json={'username': 'wrong', 'password': 'wrong'})
        data = rv.get_json()
        assert isinstance(data, dict)
        assert 'message' in data
