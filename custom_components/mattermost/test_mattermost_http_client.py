import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from aiohttp import ClientSession
from ha_mattermost.custom_components.mattermost import MattermostHTTPClient

# --- MOCKING HOME ASSISTANT DEPENDENCIES ---
# Mocking core HA components to make the test self-contained
MOCK_HA_CONFIG_ENTRY = MagicMock()
MOCK_HA_CONFIG_ENTRY.data = {}
MOCK_HA_CONFIG_ENTRY.entry_id = "mock_entry_id"

@pytest.fixture(scope="module")
def mock_ha_dependencies():
    # Patch core HA modules needed by __init__.py, which MattermostHTTPClient depends on
    with patch("homeassistant.helpers.config_validation.cv", MagicMock()) as mock_cv, \
         patch("homeassistant.config_entries.ConfigEntry", MOCK_HA_CONFIG_ENTRY), \
         patch("homeassistant.core.HomeAssistant", MagicMock()) as MockHA, \
         patch("homeassistant.exceptions.ConfigEntryNotReady", Exception) as MockCENR, \
         patch("homeassistant.helpers.discovery", MagicMock()) as mock_discovery:

        # Manually set up mocks for constants that are used in the service definition (though only __init__.py is read)
        # For the purpose of testing the client logic, mocking the entry point is sufficient.

        yield mock_cv, MockHA, MockCENR, mock_discovery

@pytest.mark.asyncio
async def test_post_message_with_priority_field(mock_ha_dependencies):
    """
    Test that the message payload correctly includes 'message_priority'
    when a non-'normal' priority is provided.
    This test now uses explicit mocks to isolate logic.
    """
    # Mock the client to isolate the test from actual network calls
    client = MattermostHTTPClient("http://test_url", "test_token")

    # Mock the session to control responses for testing the payload construction
    mock_session = AsyncMock(spec=ClientSession)

    # Mock session.post to capture the arguments passed to the request
    mock_response = AsyncMock()
    mock_response.status = 201
    mock_response.text.return_value = None
    mock_session.post.return_value.__aenter__.return_value = mock_response

    # Patch the ClientSession within the scope of this test
    with patch("aiohttp.ClientSession", return_value=mock_session):
        # Test case 1: With a specific priority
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

        # Test case 2: With default priority (should not include priority field)
        channel = "#general"
        message = "This is a normal message."
        success = await client.post_message(channel, message)

        # Check that session.post was called again and that 'message_priority' is absent
        # We check the total calls made to the mocked post method
        assert mock_session.post.call_count == 2

        # Get the arguments for the second call (the default message)
        _, second_call_kwargs = mock_session.post.call_args_list[1]
        assert "message_priority" not in second_call_kwargs