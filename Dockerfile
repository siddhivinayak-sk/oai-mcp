
FROM python:3.10-slim
WORKDIR /app

# Copy project files
COPY . .

# Install uv and project dependencies
RUN pip install --no-cache-dir uv && \
	uv pip install --system .

# Expose the port
EXPOSE 8000

# Run the MCP server using uv and the correct entry point
CMD ["uv", "run", "oai-mcp-server", "--transport", "sse"]
