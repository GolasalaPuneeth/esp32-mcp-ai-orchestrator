from abc import ABC, abstractmethod
class Itool(ABC):
    @abstractmethod
    async def light_control(self,switch:bool):
        raise NotImplementedError

    async def light_status(self):
        raise NotImplementedError

    async def on_off_metrics(self, from_time:str, to_time:str):
        raise NotImplementedError