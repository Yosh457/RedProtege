"""Pruebas unitarias de las políticas existentes, sin conectar a MySQL."""
import unittest
from unittest.mock import patch
from flask import Flask
from werkzeug.exceptions import TooManyRequests
from utils import rate_limit

class TestLimitesAutenticacion(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config.update(SECRET_KEY='secreto-exclusivo-de-pruebas', TESTING=False)

    def test_limite_excedido_devuelve_429_con_retry_after(self):
        with self.app.app_context():
            with patch.object(rate_limit, 'consumir_limite', return_value=(False, 37)):
                with self.assertRaises(TooManyRequests) as exc:
                    rate_limit.validar_limite('login', 'identificador', 5, 60)
                self.assertEqual(exc.exception.code, 429)
                self.assertEqual(exc.exception.retry_after, 37)

    def test_login_limita_por_ip_y_correo(self):
        with self.app.test_request_context('/login', method='POST', data={'email': ' Persona@Ejemplo.cl '}):
            from flask import request
            # Este test invoca directamente la función antes de registrar blueprints:
            # asignar el endpoint simula el resultado del enrutamiento.
            request.url_rule = type('Regla', (), {'endpoint': 'auth.login'})()
            with patch.object(rate_limit, 'validar_limite') as validar:
                rate_limit.limitar_autenticacion()
                self.assertEqual(validar.call_count, 2)
                self.assertEqual(validar.call_args_list[0].args[0], 'auth_general_ip')
                self.assertEqual(validar.call_args_list[1].args[0], 'login_cuenta_ip')
                self.assertIn('persona@ejemplo.cl', validar.call_args_list[1].args[1])

    def test_get_no_consume_limite(self):
        with self.app.test_request_context('/login', method='GET'):
            with patch.object(rate_limit, 'validar_limite') as validar:
                rate_limit.limitar_autenticacion()
                validar.assert_not_called()

    def test_testing_no_consume_limite_por_defecto(self):
        self.app.config['TESTING'] = True
        with self.app.test_request_context('/login', method='POST'):
            with patch.object(rate_limit, 'validar_limite') as validar:
                rate_limit.limitar_autenticacion()
                validar.assert_not_called()

if __name__ == '__main__':
    unittest.main()