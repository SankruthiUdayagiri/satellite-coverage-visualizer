import unittest
from app import app

class TestSatelliteCoverageApp(unittest.TestCase):

    def setUp(self):
        # Configure application for testing
        app.config['TESTING'] = True
        self.client = app.test_client()

    def test_home_page(self):
        """Test home page returns 200 and loads successfully."""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)

    def test_list_satellites_api(self):
        """Test list satellites endpoint returns valid list of satellites."""
        response = self.client.get('/api/satellites')
        self.assertEqual(response.status_code, 200)
        data = response.json
        self.assertTrue(isinstance(data, list))
        self.assertGreater(len(data), 0)
        
        # Verify first satellite structure
        first_sat = data[0]
        self.assertIn('name', first_sat)
        self.assertIn('orbit', first_sat)
        self.assertIn('center_lat', first_sat)
        self.assertIn('center_lon', first_sat)
        self.assertIn('coverage_radius', first_sat)

    def test_lookup_coverage_india(self):
        """Test lookup endpoint when searching coordinates in India (Hyderabad)."""
        # Hyderabad: Lat = 17.3850, Lon = 78.4867
        response = self.client.get('/api/lookup?lat=17.3850&lon=78.4867')
        self.assertEqual(response.status_code, 200)
        data = response.json
        
        self.assertTrue(data['has_coverage'])
        self.assertIsNotNone(data['recommended'])
        self.assertEqual(data['recommended']['satellite'], "SES-17")
        self.assertEqual(data['recommended']['coverage'], "Excellent")
        self.assertEqual(data['recommended']['in_range'], True)

    def test_lookup_coverage_usa(self):
        """Test lookup endpoint when searching coordinates in USA (New York)."""
        # New York: Lat = 40.7128, Lon = -74.0060
        response = self.client.get('/api/lookup?lat=40.7128&lon=-74.0060')
        self.assertEqual(response.status_code, 200)
        data = response.json
        
        self.assertTrue(data['has_coverage'])
        self.assertIsNotNone(data['recommended'])
        self.assertEqual(data['recommended']['satellite'], "SES-15")
        self.assertEqual(data['recommended']['in_range'], True)

    def test_lookup_coverage_out_of_range(self):
        """Test lookup endpoint when coordinates are completely out of range (e.g. South Pole)."""
        response = self.client.get('/api/lookup?lat=-85.0&lon=0.0')
        self.assertEqual(response.status_code, 200)
        data = response.json
        
        # Should state no coverage
        self.assertFalse(data['has_coverage'])
        # But still recommend the nearest satellite with out_of_range attributes
        self.assertIsNotNone(data['recommended'])
        self.assertEqual(data['recommended']['in_range'], False)
        self.assertEqual(data['recommended']['coverage'], "Out of Range")

    def test_satellite_telemetry(self):
        """Test telemetry endpoint returns valid dynamic metrics."""
        response = self.client.get('/api/telemetry/SES-17')
        self.assertEqual(response.status_code, 200)
        data = response.json
        
        self.assertEqual(data['satellite'], "SES-17")
        self.assertIn('status', data)
        self.assertIn('temperature', data)
        self.assertIn('power', data)
        self.assertIn('connected_users', data)
        self.assertIn('bandwidth_utilized', data)

    def test_satellite_details_page(self):
        """Test satellite specifications page displays specs for real satellite and 404 for invalid ones."""
        response = self.client.get('/satellite/SES-17')
        self.assertEqual(response.status_code, 200)
        
        # Test invalid name returns 404
        response_invalid = self.client.get('/satellite/NON_EXISTENT_SAT')
        self.assertEqual(response_invalid.status_code, 404)

if __name__ == '__main__':
    unittest.main()
