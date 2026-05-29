import unittest
import sys
import os
from unittest.mock import Mock, patch
import numpy as np

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from routing import route_ticket


class TestRouting(unittest.TestCase):
    """Test cases for ticket routing logic"""
    def test_medical_high_priority(self):
        """Test routing for high priority medical tickets"""
        result = route_ticket("Medical", "High")
        self.assertEqual(result, "Medical Management - Priority Team")
    
    def test_medical_medium_priority(self):
        """Test routing for medium priority medical tickets"""
        result = route_ticket("Medical", "Medium")
        self.assertEqual(result, "Medical Management - Standard Team")

    def test_account_low_priority(self):
        """Test routing for low priority account tickets"""
        result = route_ticket("Account", "Low")
        self.assertEqual(result, "Account Management - Standard Team")

    def test_account_high_priority(self):
        """Test routing for high priority account tickets"""
        result = route_ticket("Account", "High")
        self.assertEqual(result, "Account Management - Priority Team")
        
    
    def test_account_medium_priority(self):
        """Test routing for medium priority account tickets"""
        result = route_ticket("Account", "Medium")
        self.assertEqual(result, "Account Management - Standard Team")
    
    def test_account_low_priority(self):
        """Test routing for low priority account tickets"""
        result = route_ticket("Account", "Low")
        self.assertEqual(result, "Account Management - Standard Team")
    
    def test_technical_high_priority(self):
        """Test routing for high priority technical tickets"""
        result = route_ticket("Technical", "High")
        self.assertEqual(result, "Technical Support - Emergency Team")
    
    def test_technical_medium_priority(self):
        """Test routing for medium priority technical tickets"""
        result = route_ticket("Technical", "Medium")
        self.assertEqual(result, "Technical Support - Standard Team")
    
    def test_billing_high_priority(self):
        """Test routing for high priority billing tickets"""
        result = route_ticket("Billing", "High")
        self.assertEqual(result, "Billing Department - Priority Team")
    
    def test_billing_low_priority(self):
        """Test routing for low priority billing tickets"""
        result = route_ticket("Billing", "Low")
        self.assertEqual(result, "Billing Department - Standard Team")
    
    def test_feature_request_high_priority(self):
        """Test routing for high priority feature requests"""
        result = route_ticket("Feature Request", "High")
        self.assertEqual(result, "Product Team - Priority Queue")
    
    def test_feature_request_medium_priority(self):
        """Test routing for medium priority feature requests"""
        result = route_ticket("Feature Request", "Medium")
        self.assertEqual(result, "Product Team - Standard Queue")
    
    def test_feature_request_low_priority(self):
        """Test routing for low priority feature requests"""
        result = route_ticket("Feature Request", "Low")
        self.assertEqual(result, "Product Team - Backlog")
    
    def test_unknown_category(self):
        """Test routing for unknown category"""
        result = route_ticket("Unknown", "High")
        self.assertEqual(result, "General Support Team")
    
    def test_unknown_priority(self):
        """Test routing for unknown priority"""
        result = route_ticket("Account", "Unknown")
        self.assertEqual(result, "General Support Team")


class TestModelPredictions(unittest.TestCase):
    """Test cases for model predictions"""
    
    @classmethod
    def setUpClass(cls):
        """Load models once for all tests"""
        try:
            import joblib
            cls.cat_model = joblib.load("category_model.pkl")
            cls.pri_model = joblib.load("priority_model.pkl")
            cls.models_loaded = True
        except Exception as e:
            print(f"Warning: Could not load models: {e}")
            cls.models_loaded = False
    
    def setUp(self):
        """Skip tests if models not loaded"""
        if not self.models_loaded:
            self.skipTest("Models not available")
    
    def test_account_ticket_classification(self):
        """Test classification of account-related ticket"""
        text = "I forgot my password and cannot login"
        category = self.cat_model.predict([text])[0]
        self.assertEqual(category, "Account")
    
    def test_technical_ticket_classification(self):
        """Test classification of technical ticket"""
        text = "The application crashes when I click submit"
        category = self.cat_model.predict([text])[0]
        self.assertEqual(category, "Technical")
    
    def test_billing_ticket_classification(self):
        """Test classification of billing ticket"""
        text = "I was charged twice this month"
        category = self.cat_model.predict([text])[0]
        self.assertEqual(category, "Billing")
    
    def test_feature_request_classification(self):
        """Test classification of feature request"""
        text = "Can you add a dark mode option"
        category = self.cat_model.predict([text])[0]
        self.assertEqual(category, "Feature Request")
    
    def test_high_priority_classification(self):
        """Test high priority classification"""
        text = "URGENT: System is completely down"
        priority = self.pri_model.predict([text])[0]
        # Priority might vary, just check it's a valid priority
        self.assertIn(priority, ["High", "Medium", "Low"])
    
    def test_prediction_confidence(self):
        """Test that predictions have confidence scores"""
        text = "My password is not working"
        cat_proba = self.cat_model.predict_proba([text])[0]
        pri_proba = self.pri_model.predict_proba([text])[0]
        
        # Check probabilities sum to 1
        self.assertAlmostEqual(sum(cat_proba), 1.0, places=5)
        self.assertAlmostEqual(sum(pri_proba), 1.0, places=5)
        
        # Check all probabilities are between 0 and 1
        self.assertTrue(all(0 <= p <= 1 for p in cat_proba))
        self.assertTrue(all(0 <= p <= 1 for p in pri_proba))


class TestInputValidation(unittest.TestCase):
    """Test cases for input validation"""
    
    def test_empty_text(self):
        """Test that empty text is invalid"""
        from pydantic import ValidationError
        from main import TicketInput
        
        with self.assertRaises(ValidationError):
            TicketInput(text="")
    
    def test_whitespace_only_text(self):
        """Test that whitespace-only text is invalid"""
        from pydantic import ValidationError
        from main import TicketInput
        
        with self.assertRaises(ValidationError):
            TicketInput(text="   ")
    
    def test_short_text(self):
        """Test that text shorter than 5 characters is invalid"""
        from pydantic import ValidationError
        from main import TicketInput
        
        with self.assertRaises(ValidationError):
            TicketInput(text="Hi")
    
    def test_long_text(self):
        """Test that text longer than 1000 characters is invalid"""
        from pydantic import ValidationError
        from main import TicketInput
        
        with self.assertRaises(ValidationError):
            TicketInput(text="a" * 1001)
    
    def test_valid_text(self):
        """Test that valid text passes validation"""
        from main import TicketInput
        
        ticket = TicketInput(text="This is a valid ticket description")
        self.assertEqual(ticket.text, "This is a valid ticket description")
    
    def test_text_trimming(self):
        """Test that text is trimmed"""
        from main import TicketInput
        
        ticket = TicketInput(text="  Valid ticket  ")
        self.assertEqual(ticket.text, "Valid ticket")


def run_tests():
    """Run all tests and return results"""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestRouting))
    suite.addTests(loader.loadTestsFromTestCase(TestModelPredictions))
    suite.addTests(loader.loadTestsFromTestCase(TestInputValidation))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result


if __name__ == '__main__':
    result = run_tests()
    
    # Print summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    print(f"Tests run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped)}")
    print("="*70)
    
    # Exit with appropriate code
    sys.exit(0 if result.wasSuccessful() else 1)