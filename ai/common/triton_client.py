import tritonclient.grpc as grpcclient
import tritonclient.http as httpclient
import numpy as np
from loguru import logger
import os

class TritonClient:
    def __init__(self, url=None, protocol="grpc"):
        if url is None:
            if protocol == "grpc":
                url = os.getenv("TRITON_GRPC_URL", "localhost:8001")
            else:
                url = os.getenv("TRITON_HTTP_URL", "localhost:8000")
        
        self.url = url
        self.protocol = protocol
        self.client = None
        self._init_client()

    def _init_client(self):
        try:
            if self.protocol == "grpc":
                self.client = grpcclient.InferenceServerClient(url=self.url)
            else:
                self.client = httpclient.InferenceServerClient(url=self.url)
            logger.info(f"Triton {self.protocol.upper()} client initialized at {self.url}")
        except Exception as e:
            logger.error(f"Failed to initialize Triton client: {e}")
            raise

    def is_server_live(self):
        try:
            return self.client.is_server_live()
        except Exception:
            return False

    def is_model_ready(self, model_name):
        try:
            return self.client.is_model_ready(model_name)
        except Exception:
            return False

    def infer(self, model_name, inputs_dict, outputs_list=None):
        """
        Simple inference wrapper
        inputs_dict: { "input_name": numpy_array }
        outputs_list: [ "output_name1", "output_name2" ]
        """
        inputs = []
        for name, data in inputs_dict.items():
            if self.protocol == "grpc":
                infer_input = grpcclient.InferInput(name, data.shape, self._get_triton_type(data.dtype))
            else:
                infer_input = httpclient.InferInput(name, data.shape, self._get_triton_type(data.dtype))
            
            infer_input.set_data_from_numpy(data)
            inputs.append(infer_input)

        outputs = []
        if outputs_list:
            for name in outputs_list:
                if self.protocol == "grpc":
                    outputs.append(grpcclient.InferRequestedOutput(name))
                else:
                    outputs.append(httpclient.InferRequestedOutput(name))

        results = self.client.infer(model_name=model_name, inputs=inputs, outputs=outputs)
        return results

    def _get_triton_type(self, numpy_dtype):
        if numpy_dtype == np.float32:
            return "FP32"
        if numpy_dtype == np.int32:
            return "INT32"
        if numpy_dtype == np.int64:
            return "INT64"
        if numpy_dtype == np.object_ or numpy_dtype.type is np.bytes_:
            return "BYTES"
        return "FP32" # Default
