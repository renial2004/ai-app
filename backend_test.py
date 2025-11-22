import requests
import sys
import json
from datetime import datetime

class FakeNewsDetectorAPITester:
    def __init__(self, base_url="https://newstruth-9.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
        
        result = {
            "test_name": name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        self.test_results.append(result)
        
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"{status} - {name}")
        if details:
            print(f"   Details: {details}")

    def test_root_endpoint(self):
        """Test GET /api/ endpoint"""
        try:
            response = requests.get(f"{self.api_url}/", timeout=10)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                expected_message = "Fake News Detector API is running"
                message_correct = data.get("message") == expected_message
                if message_correct:
                    self.log_test("Root endpoint message", True, f"Correct message: {data.get('message')}")
                else:
                    self.log_test("Root endpoint message", False, f"Expected: '{expected_message}', Got: '{data.get('message')}'")
            else:
                self.log_test("Root endpoint status", False, f"Status: {response.status_code}")
                
        except Exception as e:
            self.log_test("Root endpoint", False, f"Error: {str(e)}")

    def test_predict_endpoint_valid(self):
        """Test POST /api/predict with valid input"""
        test_text = "Breaking: Scientists discover new planet in our solar system with potential for life."
        
        try:
            response = requests.post(
                f"{self.api_url}/predict",
                json={"text": test_text},
                headers={"Content-Type": "application/json"},
                timeout=30  # ML model might take time
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Check required fields
                required_fields = ["id", "text", "label", "confidence", "explanation", "timestamp"]
                missing_fields = [field for field in required_fields if field not in data]
                
                if not missing_fields:
                    # Validate field values
                    label_valid = data["label"] in ["Fake", "Real"]
                    confidence_valid = 0 <= data["confidence"] <= 1
                    text_matches = data["text"] == test_text
                    explanation_exists = len(data["explanation"]) > 0
                    
                    if all([label_valid, confidence_valid, text_matches, explanation_exists]):
                        self.log_test("Predict endpoint - valid input", True, 
                                    f"Label: {data['label']}, Confidence: {data['confidence']:.2f}")
                    else:
                        issues = []
                        if not label_valid: issues.append(f"Invalid label: {data['label']}")
                        if not confidence_valid: issues.append(f"Invalid confidence: {data['confidence']}")
                        if not text_matches: issues.append("Text mismatch")
                        if not explanation_exists: issues.append("No explanation")
                        self.log_test("Predict endpoint - field validation", False, "; ".join(issues))
                else:
                    self.log_test("Predict endpoint - response structure", False, f"Missing fields: {missing_fields}")
            else:
                self.log_test("Predict endpoint - valid input", False, f"Status: {response.status_code}, Response: {response.text}")
                
        except Exception as e:
            self.log_test("Predict endpoint - valid input", False, f"Error: {str(e)}")

    def test_predict_endpoint_validation(self):
        """Test POST /api/predict input validation"""
        
        # Test empty text
        try:
            response = requests.post(
                f"{self.api_url}/predict",
                json={"text": ""},
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 400:
                self.log_test("Predict validation - empty text", True, "Correctly rejected empty text")
            else:
                self.log_test("Predict validation - empty text", False, f"Status: {response.status_code}")
                
        except Exception as e:
            self.log_test("Predict validation - empty text", False, f"Error: {str(e)}")

        # Test short text (less than 10 characters)
        try:
            response = requests.post(
                f"{self.api_url}/predict",
                json={"text": "short"},
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 400:
                self.log_test("Predict validation - short text", True, "Correctly rejected short text")
            else:
                self.log_test("Predict validation - short text", False, f"Status: {response.status_code}")
                
        except Exception as e:
            self.log_test("Predict validation - short text", False, f"Error: {str(e)}")

    def test_history_endpoint(self):
        """Test GET /api/history endpoint"""
        try:
            response = requests.get(f"{self.api_url}/history", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                if isinstance(data, list):
                    self.log_test("History endpoint - structure", True, f"Returned {len(data)} items")
                    
                    # If there are items, validate structure
                    if len(data) > 0:
                        first_item = data[0]
                        required_fields = ["id", "text", "label", "confidence", "explanation", "timestamp"]
                        missing_fields = [field for field in required_fields if field not in first_item]
                        
                        if not missing_fields:
                            self.log_test("History endpoint - item structure", True, "All required fields present")
                        else:
                            self.log_test("History endpoint - item structure", False, f"Missing fields: {missing_fields}")
                    else:
                        self.log_test("History endpoint - empty list", True, "Empty history (expected for new database)")
                else:
                    self.log_test("History endpoint - structure", False, f"Expected list, got: {type(data)}")
            else:
                self.log_test("History endpoint", False, f"Status: {response.status_code}")
                
        except Exception as e:
            self.log_test("History endpoint", False, f"Error: {str(e)}")

    def test_history_with_limit(self):
        """Test GET /api/history with limit parameter"""
        try:
            response = requests.get(f"{self.api_url}/history?limit=5", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) <= 5:
                    self.log_test("History endpoint - limit parameter", True, f"Returned {len(data)} items (≤5)")
                else:
                    self.log_test("History endpoint - limit parameter", False, f"Returned {len(data)} items (>5)")
            else:
                self.log_test("History endpoint - limit parameter", False, f"Status: {response.status_code}")
                
        except Exception as e:
            self.log_test("History endpoint - limit parameter", False, f"Error: {str(e)}")

    def test_integration_flow(self):
        """Test complete flow: predict -> check history"""
        test_text = "Local mayor announces new infrastructure project to improve city transportation."
        
        try:
            # Make prediction
            predict_response = requests.post(
                f"{self.api_url}/predict",
                json={"text": test_text},
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            if predict_response.status_code == 200:
                prediction_data = predict_response.json()
                prediction_id = prediction_data.get("id")
                
                # Check if prediction appears in history
                import time
                time.sleep(1)  # Brief delay for database write
                
                history_response = requests.get(f"{self.api_url}/history", timeout=10)
                
                if history_response.status_code == 200:
                    history_data = history_response.json()
                    
                    # Look for our prediction in history
                    found_prediction = any(item.get("id") == prediction_id for item in history_data)
                    
                    if found_prediction:
                        self.log_test("Integration flow - predict to history", True, "Prediction stored and retrieved successfully")
                    else:
                        self.log_test("Integration flow - predict to history", False, "Prediction not found in history")
                else:
                    self.log_test("Integration flow - history retrieval", False, f"History status: {history_response.status_code}")
            else:
                self.log_test("Integration flow - prediction", False, f"Predict status: {predict_response.status_code}")
                
        except Exception as e:
            self.log_test("Integration flow", False, f"Error: {str(e)}")

    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting Fake News Detector Backend API Tests")
        print(f"Testing against: {self.api_url}")
        print("=" * 60)
        
        # Test individual endpoints
        self.test_root_endpoint()
        self.test_predict_endpoint_valid()
        self.test_predict_endpoint_validation()
        self.test_history_endpoint()
        self.test_history_with_limit()
        
        # Test integration
        self.test_integration_flow()
        
        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All backend tests passed!")
            return True
        else:
            print(f"⚠️  {self.tests_run - self.tests_passed} tests failed")
            return False

def main():
    tester = FakeNewsDetectorAPITester()
    success = tester.run_all_tests()
    
    # Save detailed results
    with open("/app/backend_test_results.json", "w") as f:
        json.dump({
            "summary": {
                "total_tests": tester.tests_run,
                "passed_tests": tester.tests_passed,
                "success_rate": tester.tests_passed / tester.tests_run if tester.tests_run > 0 else 0,
                "timestamp": datetime.now().isoformat()
            },
            "detailed_results": tester.test_results
        }, f, indent=2)
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())