import json
import random
import os

class EventSimulator:
    """
    Simulates real-time emergency reports (signals) in English and Roman Urdu.
    Loads reports from mock_signals.json.
    """
    def __init__(self):
        self.data_path = os.path.join(os.path.dirname(__file__), "..", "data", "mock_signals.json")
        self.load_signals()
        
    def load_signals(self):
        try:
            with open(self.data_path, "r", encoding="utf-8") as f:
                self.signals = json.load(f)
        except Exception as e:
            print(f"Error loading mock signals: {e}")
            self.signals = []
            
    def get_all_signals(self):
        """Return all simulated signals."""
        return self.signals
        
    def get_random_signal(self):
        """Return a random signal."""
        if not self.signals:
            return None
        return random.choice(self.signals)
        
    def get_signals_by_type(self, crisis_type):
        """Filter signals by expected crisis type."""
        return [s for s in self.signals if s.get("expected_type") == crisis_type]
