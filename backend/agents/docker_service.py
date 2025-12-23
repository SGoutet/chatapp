"""
Docker service for running Alex agent in isolation
"""
import docker
import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)


class AlexDockerService:
    """
    Service for running Alex agent in a Docker container
    """
    
    def __init__(self):
        self.client = docker.from_env()
        self.container: Optional[docker.models.containers.Container] = None
        self.image_name = "alex-agent:latest"
    
    def build_image(self, dockerfile_path: str = "backend/agents/Dockerfile"):
        """Build the Docker image for Alex agent"""
        try:
            logger.info(f"Building Docker image {self.image_name}")
            self.client.images.build(
                path=os.path.dirname(dockerfile_path),
                dockerfile=os.path.basename(dockerfile_path),
                tag=self.image_name,
                rm=True
            )
            logger.info("Docker image built successfully")
        except Exception as e:
            logger.error(f"Error building Docker image: {e}")
            raise
    
    def start_container(self):
        """Start the Docker container"""
        try:
            if self.container is not None:
                logger.warning("Container already running")
                return
            
            logger.info("Starting Docker container")
            self.container = self.client.containers.run(
                self.image_name,
                detach=True,
                ports={'8001/tcp': 8001},
                environment={
                    'HF_API_TOKEN': os.getenv('HF_API_TOKEN', ''),
                    'WEATHER_API_KEY': os.getenv('WEATHER_API_KEY', ''),
                },
                volumes={
                    os.path.abspath('backend/agents'): {'bind': '/app', 'mode': 'ro'}
                }
            )
            logger.info(f"Container started: {self.container.id}")
        except Exception as e:
            logger.error(f"Error starting container: {e}")
            raise
    
    def stop_container(self):
        """Stop the Docker container"""
        if self.container:
            try:
                self.container.stop()
                self.container.remove()
                self.container = None
                logger.info("Container stopped")
            except Exception as e:
                logger.error(f"Error stopping container: {e}")
    
    def process_message(self, message: str) -> str:
        """
        Process a message through the Docker container
        
        This would typically make an HTTP request to the container
        """
        # Placeholder - in full implementation, this would make HTTP request
        # to the containerized agent service
        return "Docker agent processing not yet fully implemented"


# Global service instance
_docker_service: Optional[AlexDockerService] = None


def get_docker_service() -> AlexDockerService:
    """Get or create the Docker service instance"""
    global _docker_service
    if _docker_service is None:
        _docker_service = AlexDockerService()
    return _docker_service


