"""La construccion de la URI de Mongo, que es facil de romper en silencio."""

from app.core.config import Configuracion


def test_inyecta_usuario_y_contrasena_en_la_uri_de_atlas():
    c = Configuracion(
        mongo_uri="mongodb+srv://hansei.iy8v3db.mongodb.net/?appName=Hansei",
        mongo_user="usuario",
        mongo_password="secreto",
    )
    assert c.uri_mongo == "mongodb+srv://usuario:secreto@hansei.iy8v3db.mongodb.net/?appName=Hansei"


def test_escapa_las_contrasenas_con_caracteres_raros():
    """Atlas genera contrasenas con @ / : y demas. En crudo rompen la URI y el
    error que sale no se parece en nada a la causa."""
    c = Configuracion(
        mongo_uri="mongodb+srv://hansei.mongodb.net/",
        mongo_user="usuario",
        mongo_password="p@ss/wor:d",
    )
    assert "p%40ss%2Fwor%3Ad" in c.uri_mongo
    assert c.uri_mongo.count("@") == 1


def test_respeta_una_uri_que_ya_trae_credenciales():
    completa = "mongodb+srv://otro:clave@hansei.mongodb.net/"
    c = Configuracion(mongo_uri=completa, mongo_user="usuario", mongo_password="secreto")
    assert c.uri_mongo == completa


def test_los_origenes_cors_se_parten_y_se_limpian():
    c = Configuracion(cors_origins="http://localhost:5173, https://hansei.app/ ")
    assert c.origenes_cors == ["http://localhost:5173", "https://hansei.app"]
