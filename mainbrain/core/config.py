"""Central configuration via pydantic-settings (env vars / .env file)."""

from pydantic_settings import BaseSettings


class RedisSettings(BaseSettings):
    host: str = "localhost"
    port: int = 6379
    db: int = 0

    model_config = {"env_prefix": "REDIS_"}


class KafkaSettings(BaseSettings):
    bootstrap_servers: str = "localhost:9092"
    topic_raw_iq: str = "mainbrain.raw_iq"
    topic_detections: str = "mainbrain.detections"
    topic_classifications: str = "mainbrain.classifications"

    model_config = {"env_prefix": "KAFKA_"}


class ZMQSettings(BaseSettings):
    sub_endpoint: str = "tcp://127.0.0.1:5555"
    pub_endpoint: str = "tcp://127.0.0.1:5556"

    model_config = {"env_prefix": "ZMQ_"}


class SDRSettings(BaseSettings):
    device_type: str = "hackrf"
    center_freq_hz: int = 433_000_000
    sample_rate_hz: int = 2_000_000
    gain_db: int = 40
    iq_file_path: str = ""

    model_config = {"env_prefix": "SDR_"}


class ClassifierSettings(BaseSettings):
    model_path: str = "models/torchsig_classifier.pt"
    confidence_threshold: float = 0.7
    device: str = "cpu"

    model_config = {"env_prefix": "CLASSIFIER_"}


class Settings(BaseSettings):
    app_name: str = "MAINBRAIN"
    debug: bool = False
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    redis: RedisSettings = RedisSettings()
    kafka: KafkaSettings = KafkaSettings()
    zmq: ZMQSettings = ZMQSettings()
    sdr: SDRSettings = SDRSettings()
    classifier: ClassifierSettings = ClassifierSettings()

    model_config = {"env_prefix": "MAINBRAIN_"}


settings = Settings()
