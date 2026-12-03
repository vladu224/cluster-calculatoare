python3 -m grpc_tools.protoc \
  -I libs/auth_client/protos \
  --python_out=libs/auth_client/src \
  --grpc_python_out=libs/auth_client/src \
  --pyi_out=libs/auth_client/src \
  libs/auth_client/protos/auth_client/auth.proto