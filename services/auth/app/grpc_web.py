from sonora.wsgi import grpcWSGI
from waitress import serve

from auth_client import auth_pb2_grpc
from app.config import settings


CORS_HEADERS = [
    ("Access-Control-Allow-Origin", settings.cors_origin),
    ("Access-Control-Allow-Methods", "POST, OPTIONS"),
    ("Access-Control-Allow-Headers", "*"),
    ("Access-Control-Expose-Headers", "*"),
]


class GrpcWebApp(grpcWSGI):
    def add_registered_method_handlers(self, service_name, method_handlers):
        pass


    def __call__(self, env, start_response):
        if env["REQUEST_METHOD"] == "OPTIONS":
            start_response("204 No Content", CORS_HEADERS)
            return []

        def start_response_with_cors(status, headers, exc_info=None):
            return start_response(status, headers + CORS_HEADERS, exc_info)

        return super().__call__(env, start_response_with_cors)


def serve_grpc_web(servicer) -> None:
    app = GrpcWebApp(enable_cors=False)
    auth_pb2_grpc.add_AuthServiceServicer_to_server(servicer, app)
    serve(app, host="0.0.0.0", port=settings.grpc_web_port)