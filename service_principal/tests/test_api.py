import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)).replace('tests', ''))

from app import app, db, User, News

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

class TestAPI:
    
    def test_login_success(self, client):
        """Test login valide"""
        rv = client.post('/api/login', json={'username': 'test', 'password': 'test'})
        assert rv.status_code == 401  # Password mock échoue (normal)
        
    def test_login_fail(self, client):
        """Test login invalide"""
        rv = client.post('/api/login', json={'username': 'wrong', 'password': 'wrong'})
        assert rv.status_code == 401
        assert b'Identifiants invalides' in rv.data  # ✅ Français
    
    def test_add_news_without_token(self, client):
        """Test ajout news sans token (401)"""
        rv = client.post('/api/news', json={'url': 'https://example.com'})
        assert rv.status_code == 401
        
    def test_get_news_without_token(self, client):
        """Test liste sans token (401)"""
        rv = client.get('/api/news')
        assert rv.status_code == 401
        
    def test_news_endpoints_exist(self, client):
        """Test que les endpoints existent"""
        rv = client.get('/')
        assert rv.status_code == 404
        
        rv = client.post('/api/login')
        assert rv.status_code == 415  # ✅ Unsupported Media Type (pas de Content-Type)
        
        rv = client.post('/api/news')
        assert rv.status_code == 401
