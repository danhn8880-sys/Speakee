class SummarizerBase:
    def __init__(self):
        pass
        
    def get_summary(self, audio_data, **kwargs) -> str:
        raise NotImplementedError("Subclass must implement this method")
    
    def load_model(self):
        raise NotImplementedError("Subclass must implement this method")
    
    def unload_model(self):
        raise NotImplementedError("Subclass must implement this method")
    
    def __del__(self):
        pass 
        