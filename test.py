from locust import HttpUser ,task,between
import uuid

class APIuser(HttpUser):
    wait_time=between(1,2)
    
    @task
    def test_api(self):
        unique_id=uuid.uuid4().hex[:12]
        payload={
            "username": f"user_{unique_id}",

            "email": f"user_{unique_id}@gmail.com",

            "password": "TestPassword123!"
        }
        self.client.post("/register",json=payload,name="/register")