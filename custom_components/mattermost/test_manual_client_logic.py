import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from aiohttp import ClientSession
from ha_mattermost.custom_components.mattermost import MattermostHTTPClient

# --- Setup Mocks to isolate logic ---
# Mocking core HA components needed for MattermostHTTPClient instantiation
class MockConfigEntry:
    def __init__(self, data):
        self.data = data
        self.entry_id = "mock_entry_id"

# Create a mock version of the necessary context/dependencies
# We only need to mock enough to allow the client instantiation to pass if necessary,
# but since we are testing the methods, we will focus on mocking dependencies used in the methods.

@pytest.mark.asyncio
async def test_post_message_priority_logic():
    """
    Manually tests the logic change: Does post_message correctly send the 'message_priority'
    field when a non-'normal' priority is provided?
    """
    # Mocking the entire aiohttp ClientSession to control the network calls
    mock_session = AsyncMock(spec=ClientSession)

    # Mock the response object that post() will return
    mock_response = AsyncMock()
    mock_response.status = 201
    mock_response.text.return_value = None
    mock_session.post.return_value.__aenter__.return_value = mock_response

    # Patch ClientSession globally for this test scope
    with patch("aiohttp.ClientSession", return_value=mock_session):
        # Instantiate client (this still requires the base_url and token, which are placeholders)
        client = MattermostHTTPClient("http://test_url", "test_token")

        # --- Test Case 1: With a specific priority ---
        channel = "#general"
        message = "This is a high-priority alert."
        priority = "high"

        success = await client.post_message(channel, message, priority=priority)

        # Assertions to check if the API call was attempted with the correct payload
        assert success is True
        # Check that session.post was called with JSON data containing 'message_priority'
        mock_session.post.assert_called_once()
        call_args, _ = mock_session.post.call_args
        kwargs = call_args[1] # The json argument
        assert "message_priority" in kwargs
        assert kwargs["message_priority"] == priority

        # --- Test Case 2: With default priority (should not include priority field) ---
        channel = "#general"
        message = "This is a normal message."
        await client.post_message(channel, message)

        # Check that session.post was called again and that 'message_priority' is absent
        assert mock_session.post.call_count == 2

        # Get the arguments for the second call (the default message)
        _, second_call_kwargs = mock_session.post.call_args_list[1]
        assert "message_priority" not in second_call_kwargs