"""
OpenTelemetry configuration for the backend application.
Provides distributed tracing across UI to backend components.
"""

import os
import logging
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.semconv.resource import ResourceAttributes
import socket

# Service name for telemetry
SERVICE_NAME = "talk2data-backend"

# Exporter endpoint - default for local Jaeger
JAEGER_ENDPOINT = os.environ.get("JAEGER_ENDPOINT", "http://localhost:14268/api/traces")
OTLP_ENDPOINT = os.environ.get("OTLP_ENDPOINT", "http://localhost:4317")

# Configure logging
logger = logging.getLogger(__name__)

def is_port_open(host, port, timeout=3):
    """Check if a port is open on the given host"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except:
        return False

def setup_telemetry(app=None):
    """
    Set up OpenTelemetry with Jaeger exporter.
    
    Args:
        app: FastAPI application to instrument (optional)
    """
    # Create a resource with service information
    resource = Resource.create({
        ResourceAttributes.SERVICE_NAME: SERVICE_NAME,
        ResourceAttributes.SERVICE_NAMESPACE: "talk2data",
        ResourceAttributes.SERVICE_VERSION: "1.0.0",
        ResourceAttributes.DEPLOYMENT_ENVIRONMENT: os.environ.get("DEPLOYMENT_ENV", "development"),
    })
    
    # Create a tracer provider
    tracer_provider = TracerProvider(resource=resource)
    
    # Check if Jaeger and OTLP services are running
    jaeger_available = is_port_open("localhost", 14268)
    otlp_available = is_port_open("localhost", 4317)
    
    if jaeger_available or otlp_available:
        if jaeger_available:
            try:
                # Set up Jaeger exporter
                jaeger_exporter = JaegerExporter(
                    agent_host_name=os.environ.get("JAEGER_AGENT_HOST", "localhost"),
                    agent_port=int(os.environ.get("JAEGER_AGENT_PORT", 6831)),
                    collector_endpoint=JAEGER_ENDPOINT,
                )
                # Add Jaeger exporter to the tracer provider
                tracer_provider.add_span_processor(BatchSpanProcessor(jaeger_exporter))
                logger.info("Jaeger exporter configured successfully")
            except Exception as e:
                logger.warning(f"Failed to configure Jaeger exporter: {str(e)}")
        
        if otlp_available:
            try:
                # OTLP exporter for compatibility with other backends
                otlp_exporter = OTLPSpanExporter(endpoint=OTLP_ENDPOINT)
                # Add OTLP exporter to the tracer provider
                tracer_provider.add_span_processor(BatchSpanProcessor(otlp_exporter))
                logger.info("OTLP exporter configured successfully")
            except Exception as e:
                logger.warning(f"Failed to configure OTLP exporter: {str(e)}")
    else:
        # If no external services are available, use console exporter for local development
        logger.warning("No telemetry services detected. Using console exporter as fallback.")
        console_exporter = ConsoleSpanExporter()
        tracer_provider.add_span_processor(BatchSpanProcessor(console_exporter))
    
    # Set the global tracer provider
    trace.set_tracer_provider(tracer_provider)
    
    # If a FastAPI app is provided, instrument it
    if app:
        FastAPIInstrumentor.instrument_app(app, tracer_provider=tracer_provider)
    
    # Return the tracer for further usage
    return trace.get_tracer(__name__)

def get_tracer(name):
    """
    Get a tracer for a specific module.
    
    Args:
        name: Name of the module (typically __name__)
        
    Returns:
        Tracer instance
    """
    return trace.get_tracer(name)

def extract_request_id_from_headers(headers):
    """
    Extract request ID from headers to link with frontend traces.
    
    Args:
        headers: Request headers
        
    Returns:
        Request ID string or None
    """
    # Check for standard traceparent or custom request-id header
    request_id = headers.get("request-id", None)
    if not request_id:
        request_id = headers.get("x-request-id", None)
    
    return request_id

def create_span(tracer, name, parent_span=None, request_id=None, attributes=None):
    """
    Create a span with the given name and attributes.
    
    Args:
        tracer: Tracer instance
        name: Name of the span
        parent_span: Parent span (optional)
        request_id: Request ID (optional)
        attributes: Additional attributes (optional)
        
    Returns:
        Span context manager
    """
    # Create attribute dictionary if not provided
    if attributes is None:
        attributes = {}
    
    # Add request_id to attributes if available
    if request_id:
        attributes["request.id"] = request_id
    
    # Use the parent span context or start a new one
    if parent_span:
        return tracer.start_as_current_span(name, context=parent_span.get_span_context(), attributes=attributes)
    else:
        return tracer.start_as_current_span(name, attributes=attributes) 