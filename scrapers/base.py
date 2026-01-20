from abc import ABC, abstractmethod

class BaseScraper(ABC):
    def __init__(self, session, site_config=None):
        self.session = session
        self.site_config = site_config or {}
        self.name = self.site_config.get('name', self.__class__.__name__)

    @abstractmethod
    def fetch_data(self):
        """
        Fetches data from the target website.
        Returns a list of dictionaries with keys: 'Date', 'Title', 'Link'.
        """
        pass
