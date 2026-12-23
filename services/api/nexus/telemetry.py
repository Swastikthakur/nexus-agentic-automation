"""Optional OpenTelemetry console spans. Never capture objective text or tool payloads."""
import os
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

def configure():
    if os.getenv("NEXUS_TRACE_CONSOLE")=="1":
        provider=TracerProvider(resource=Resource.create({"service.name":"nexus-agentic-automation"}))
        provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
        trace.set_tracer_provider(provider)
        return provider
    return None

tracer=trace.get_tracer("nexus.engine")
