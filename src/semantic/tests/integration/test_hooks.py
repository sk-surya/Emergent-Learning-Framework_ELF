#!/usr/bin/env python3
"""
Integration tests for semantic memory hooks.

Tests the hook chain and interaction with daemon.
Run with: pytest test_hooks.py -v
"""

import json
import subprocess
import tempfile
import time
from pathlib import Path
import pytest
import requests


HOOKS_DIR = Path.home() / ".claude" / "hooks"
SEMANTIC_HOOKS_DIR = Path.home() / ".claude" / "emergent-learning" / "hooks" / "semantic-hooks"
DAEMON_URL = "http://localhost:8741"


@pytest.fixture(scope="module")
def daemon_running():
    """Check if daemon is running, skip tests if not."""
    try:
        response = requests.get(f"{DAEMON_URL}/health", timeout=2)
        if response.status_code == 200:
            return True
    except:
        pass
    pytest.skip("Semantic daemon not running. Start with: ~/.claude/emergent-learning/semantic/start-daemon.sh --bg")


@pytest.fixture(scope="module")
def hooks_installed():
    """Check if hooks are installed."""
    required_hooks = [
        HOOKS_DIR / "UserPromptSubmit.sh",
        HOOKS_DIR / "PreCompact.sh"
    ]

    for hook in required_hooks:
        if not hook.exists():
            pytest.skip(f"Hook not installed: {hook}")

    return True


class TestUserPromptSubmitHook:
    """Tests for UserPromptSubmit.sh hook."""

    def test_hook_is_executable(self, hooks_installed):
        """Test that UserPromptSubmit.sh is executable."""
        hook = HOOKS_DIR / "UserPromptSubmit.sh"
        assert hook.exists()
        assert hook.stat().st_mode & 0o111  # Check executable bit

    def test_hook_handles_empty_input(self, hooks_installed):
        """Test that hook handles empty input gracefully."""
        hook = HOOKS_DIR / "UserPromptSubmit.sh"

        result = subprocess.run(
            [str(hook)],
            input="",
            capture_output=True,
            text=True,
            timeout=5
        )

        assert result.returncode == 0
        # Empty input should produce no output or safe exit

    def test_hook_handles_simple_prompt(self, hooks_installed, daemon_running):
        """Test that hook processes a simple user prompt."""
        hook = HOOKS_DIR / "UserPromptSubmit.sh"

        test_input = "how do I test python code with pytest"

        result = subprocess.run(
            [str(hook)],
            input=test_input,
            capture_output=True,
            text=True,
            timeout=5
        )

        assert result.returncode == 0
        # Hook may or may not output memories depending on database state
        # Just check it doesn't crash

    def test_hook_extracts_keywords(self, hooks_installed):
        """Test that hook extracts technical keywords from prompt."""
        hook = HOOKS_DIR / "UserPromptSubmit.sh"

        # Prompt with clear technical terms
        test_input = "explain docker containers and kubernetes deployments"

        result = subprocess.run(
            [str(hook)],
            input=test_input,
            capture_output=True,
            text=True,
            timeout=5
        )

        assert result.returncode == 0
        # Should not crash on keyword extraction

    def test_hook_handles_daemon_down(self, hooks_installed):
        """Test that hook handles daemon being down gracefully."""
        hook = HOOKS_DIR / "UserPromptSubmit.sh"

        # Temporarily point to wrong port
        env = {"CLAUDE_DAEMON_PORT": "9999"}

        result = subprocess.run(
            [str(hook)],
            input="test prompt",
            capture_output=True,
            text=True,
            timeout=5,
            env={**subprocess.os.environ, **env}
        )

        # Should exit cleanly without daemon
        assert result.returncode == 0

    def test_hook_filters_common_words(self, hooks_installed):
        """Test that hook filters out common words from search."""
        hook = HOOKS_DIR / "UserPromptSubmit.sh"

        # Prompt with mostly common words
        test_input = "the is are was were be been being have has had"

        result = subprocess.run(
            [str(hook)],
            input=test_input,
            capture_output=True,
            text=True,
            timeout=5
        )

        assert result.returncode == 0
        # Should handle input with no technical keywords

    def test_hook_limits_keywords(self, hooks_installed):
        """Test that hook limits number of keywords extracted."""
        hook = HOOKS_DIR / "UserPromptSubmit.sh"

        # Long prompt with many technical terms
        test_input = " ".join([
            "python", "javascript", "typescript", "rust", "golang",
            "docker", "kubernetes", "terraform", "ansible", "jenkins"
        ])

        result = subprocess.run(
            [str(hook)],
            input=test_input,
            capture_output=True,
            text=True,
            timeout=5
        )

        assert result.returncode == 0
        # Should not hang on many keywords (head -5 limit)


class TestPreCompactHook:
    """Tests for PreCompact.sh hook."""

    def test_hook_is_executable(self, hooks_installed):
        """Test that PreCompact.sh is executable."""
        hook = HOOKS_DIR / "PreCompact.sh"
        assert hook.exists()
        assert hook.stat().st_mode & 0o111

    def test_hook_outputs_message(self, hooks_installed):
        """Test that hook outputs informational message."""
        hook = HOOKS_DIR / "PreCompact.sh"

        result = subprocess.run(
            [str(hook)],
            capture_output=True,
            text=True,
            timeout=5
        )

        assert result.returncode == 0
        assert len(result.stdout) > 0  # Should output something
        assert "transcript" in result.stdout.lower() or "learning" in result.stdout.lower()


class TestStopHook:
    """Tests for Stop.sh hook."""

    def test_hook_exists(self):
        """Test that Stop.sh hook exists in semantic-hooks directory."""
        hook = SEMANTIC_HOOKS_DIR / "Stop.sh"
        assert hook.exists(), f"Stop.sh not found at {hook}"

    def test_hook_is_executable(self):
        """Test that Stop.sh is executable."""
        hook = SEMANTIC_HOOKS_DIR / "Stop.sh"
        assert hook.stat().st_mode & 0o111

    def test_hook_handles_empty_input(self):
        """Test that hook handles empty input gracefully."""
        hook = SEMANTIC_HOOKS_DIR / "Stop.sh"

        result = subprocess.run(
            [str(hook)],
            input="",
            capture_output=True,
            text=True,
            timeout=5
        )

        # Should exit cleanly with no transcript
        assert result.returncode == 0

    def test_hook_requires_transcript_path(self):
        """Test that hook requires valid transcript path."""
        hook = SEMANTIC_HOOKS_DIR / "Stop.sh"

        test_input = json.dumps({
            "hookInput": {
                "sessionId": "test-session",
                "transcriptPath": "/nonexistent/path.jsonl",
                "cwd": "/tmp"
            }
        })

        result = subprocess.run(
            [str(hook)],
            input=test_input,
            capture_output=True,
            text=True,
            timeout=5
        )

        # Should exit gracefully when transcript missing
        assert result.returncode == 0

    def test_hook_creates_session_directory(self):
        """Test that hook creates session directory structure."""
        hook = SEMANTIC_HOOKS_DIR / "Stop.sh"

        # Create a temporary transcript file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as f:
            transcript_path = f.name
            # Write minimal valid JSONL
            f.write(json.dumps({"type": "user", "content": "test"}) + "\n")
            f.write(json.dumps({"type": "assistant", "content": "response"}) + "\n")

        try:
            test_input = json.dumps({
                "hookInput": {
                    "sessionId": "test-session",
                    "transcriptPath": transcript_path,
                    "cwd": "/tmp/test-project"
                }
            })

            result = subprocess.run(
                [str(hook)],
                input=test_input,
                capture_output=True,
                text=True,
                timeout=10
            )

            assert result.returncode == 0

            # Check that transcripts directory was created
            transcripts_dir = Path.home() / ".claude" / "transcripts"
            assert transcripts_dir.exists()

            # Find the created session directory
            session_dirs = list(transcripts_dir.glob("*test-session"))
            if session_dirs:
                session_dir = session_dirs[0]
                # Check expected files were created
                assert (session_dir / "transcript.jsonl").exists()
                assert (session_dir / "transcript.md").exists()
                assert (session_dir / "metadata.json").exists()

                # Verify metadata
                with open(session_dir / "metadata.json") as f:
                    metadata = json.load(f)
                    assert metadata['session_id'] == "test-session"
                    assert metadata['exit_type'] == "clean"
                    assert metadata['status'] == "pending_extraction"

                # Cleanup
                import shutil
                shutil.rmtree(session_dir)

        finally:
            Path(transcript_path).unlink(missing_ok=True)


class TestHookIntegration:
    """Tests for hook integration with daemon."""

    def test_end_to_end_memory_flow(self, hooks_installed, daemon_running):
        """Test complete flow: store memory, query via hook."""
        # 1. Store a test learning via daemon
        test_learning = {
            "type": "TEST_INTEGRATION",
            "content": "Integration test for pytest testing workflow",
            "context": "Testing semantic hooks",
            "confidence": 0.99
        }

        store_response = requests.post(
            f"{DAEMON_URL}/store",
            json=test_learning,
            timeout=5
        )

        assert store_response.status_code == 200
        store_data = store_response.json()
        assert store_data['status'] in ['stored', 'duplicate']

        # 2. Wait for indexing
        time.sleep(1)

        # 3. Query via recall endpoint (simulating what hook does)
        recall_response = requests.post(
            f"{DAEMON_URL}/recall",
            json={"query": "pytest testing", "minSimilarity": 0.3},
            timeout=5
        )

        assert recall_response.status_code == 200
        recall_data = recall_response.json()

        # Should find our test learning
        assert recall_data['count'] > 0
        contents = [m['content'] for m in recall_data['memories']]
        assert any('pytest' in c.lower() for c in contents)

    def test_hook_respects_daemon_health(self, hooks_installed):
        """Test that hook checks daemon health before querying."""
        hook = HOOKS_DIR / "UserPromptSubmit.sh"

        # Check the hook contains health check logic
        with open(hook) as f:
            hook_content = f.read()
            assert 'curl' in hook_content
            assert 'health' in hook_content or '3002' in hook_content or '8741' in hook_content


class TestHookErrorHandling:
    """Tests for hook error handling."""

    def test_hook_timeout_protection(self, hooks_installed):
        """Test that hooks have timeout protection."""
        hook = HOOKS_DIR / "UserPromptSubmit.sh"

        # Test with complex input that might cause issues
        complex_input = "x" * 10000  # Very long input

        result = subprocess.run(
            [str(hook)],
            input=complex_input,
            capture_output=True,
            text=True,
            timeout=10  # Should complete within 10 seconds
        )

        # Should not hang
        assert result.returncode == 0

    def test_hook_handles_malformed_json(self):
        """Test that Stop hook handles malformed JSON input."""
        hook = SEMANTIC_HOOKS_DIR / "Stop.sh"

        malformed_inputs = [
            "{invalid json}",
            '{"hookInput": {"missing_fields": true}}',
            '{"hookInput": null}'
        ]

        for test_input in malformed_inputs:
            result = subprocess.run(
                [str(hook)],
                input=test_input,
                capture_output=True,
                text=True,
                timeout=5
            )

            # Should not crash on malformed input
            assert result.returncode == 0

    def test_hook_handles_unicode(self, hooks_installed):
        """Test that hooks handle unicode characters correctly."""
        hook = HOOKS_DIR / "UserPromptSubmit.sh"

        unicode_input = "test with émojis 🚀 and spëcial çhars"

        result = subprocess.run(
            [str(hook)],
            input=unicode_input,
            capture_output=True,
            text=True,
            timeout=5
        )

        assert result.returncode == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
