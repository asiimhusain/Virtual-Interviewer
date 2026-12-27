# Unit tests for services/api_service.py
import unittest
from unittest.mock import patch, MagicMock
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from services.api_service import (
    format_code_blocks,
    analyze_tone,
    evaluate_answer,
    fetch_unique_interview_questions,
    interview_question_ids,
)


class TestFormatCodeBlocks(unittest.TestCase):
    """Test cases for format_code_blocks function"""
    
    def test_format_code_blocks_with_python_code(self):
        """Test formatting Python code blocks"""
        input_text = "```python\ndef hello():\n    print('Hello')\n```"
        result = format_code_blocks(input_text)
        self.assertIn('```python', result)
        self.assertIn("def hello():", result)
    
    def test_format_code_blocks_with_no_code(self):
        """Test text without code blocks"""
        input_text = "This is plain text without code"
        result = format_code_blocks(input_text)
        self.assertEqual(result, input_text)
    
    def test_format_code_blocks_with_empty_input(self):
        """Test with empty or None input"""
        self.assertIsNone(format_code_blocks(None))
        self.assertEqual(format_code_blocks(""), "")
    
    def test_format_code_blocks_preserves_indentation(self):
        """Test that code block indentation is preserved"""
        input_text = "```javascript\nfunction test() {\n  return true;\n}\n```"
        result = format_code_blocks(input_text)
        self.assertIn('function test()', result)
        self.assertIn('return true;', result)


class TestAnalyzeTone(unittest.TestCase):
    """Test cases for analyze_tone function"""
    
    def test_analyze_tone_with_confident_answer(self):
        """Test tone analysis for confident answers"""
        answer = "I am very confident in my understanding of Python. It's an excellent language for data science and web development."
        result = analyze_tone(answer)
        self.assertIn('score', result)
        self.assertIn('tone', result)
        self.assertIn('feedback', result)
        self.assertIsInstance(result['score'], str)
        self.assertTrue(result['score'].endswith('%'))
    
    def test_analyze_tone_with_weak_answer(self):
        """Test tone analysis for weak/missing answers"""
        weak_answers = ["idk", "I don't know", "pata nahi", "?", "nahi"]
        for answer in weak_answers:
            result = analyze_tone(answer)
            self.assertEqual(result['tone'], "Missing or Weak")
            self.assertEqual(result['score'], "0%")
    
    def test_analyze_tone_with_short_answer(self):
        """Test tone analysis for very short answers"""
        result = analyze_tone("yes")
        self.assertEqual(result['tone'], "Missing or Weak")
    
    def test_analyze_tone_with_neutral_answer(self):
        """Test tone analysis for neutral answers"""
        answer = "Python is a programming language that is used for various applications."
        result = analyze_tone(answer)
        self.assertIn('tone', result)
        self.assertIn('feedback', result)
    
    def test_analyze_tone_with_negative_language(self):
        """Test tone analysis with negative language"""
        answer = "I'm not sure about this. It's very difficult and confusing."
        result = analyze_tone(answer)
        self.assertIn('tone', result)
        self.assertIn('feedback', result)


class TestEvaluateAnswer(unittest.TestCase):
    """Test cases for evaluate_answer function"""

    def setUp(self):
        self.api_key = patch.dict(os.environ, {
            'OPENROUTER_EVALUATION_API_KEY': 'test-key',
            'OPENROUTER_EVALUATION_API_KEY2': '',
            'OPENROUTER_EVALUATION_API_KEY3': '',
        })
        self.api_key.start()

    def tearDown(self):
        self.api_key.stop()

    @patch.dict(os.environ, {
        'OPENROUTER_EVALUATION_API_KEY2': 'backup-test-key',
        'OPENROUTER_EVALUATION_API_KEY3': 'third-test-key',
    })
    @patch('services.api_service.requests.post')
    def test_tries_third_key_when_first_two_fail(self, mock_post):
        success = MagicMock(status_code=200)
        success.json.return_value = {
            'output_text': '{"score": 80, "tone": "Clear", "feedback": "Relevant answer.", "expected_answer": "Document the handoff."}'
        }
        mock_post.side_effect = [MagicMock(status_code=402), MagicMock(status_code=401), success]

        result = evaluate_answer('How would you document a handoff?', 'Record the owner and next step.')

        self.assertEqual(result['score'], 80)
        self.assertEqual(
            [call.kwargs['headers']['Authorization'] for call in mock_post.call_args_list],
            ['Bearer test-key', 'Bearer backup-test-key', 'Bearer third-test-key'],
        )
        self.assertTrue(all(call.kwargs['json']['max_output_tokens'] == 350
                            for call in mock_post.call_args_list))

    @patch.dict(os.environ, {'OPENROUTER_EVALUATION_API_KEY2': 'backup-test-key'})
    @patch('services.api_service.requests.post')
    def test_retries_rejected_primary_with_second_key(self, mock_post):
        rejected = MagicMock(status_code=401)
        success = MagicMock(status_code=200)
        success.json.return_value = {
            'output_text': '{"score": 0, "tone": "Unclear", "feedback": "The response did not address the question.", "expected_answer": "Describe the handoff and identify the next owner."}'
        }
        mock_post.side_effect = [rejected, success]

        result = evaluate_answer('How would you document a handoff?', 'gfdfg')

        self.assertEqual(result['score'], 0)
        self.assertEqual(
            [call.kwargs['headers']['Authorization'] for call in mock_post.call_args_list],
            ['Bearer test-key', 'Bearer backup-test-key'],
        )
    
    @patch('services.api_service.requests.post')
    def test_evaluate_answer_programming_question(self, mock_post):
        """Test evaluation of programming question answers"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'output': [{'type': 'message', 'content': [
                {'type': 'output_text', 'text': '{"score": 85, "tone": "Good solution", "feedback": "Well structured code", "expected_answer": "def example(): pass"}'},
            ]}]
        }
        mock_post.return_value = mock_response
        
        question = "Write a function to reverse a string"
        answer = "def reverse_string(s): return s[::-1]"
        result = evaluate_answer(question, answer)
        
        self.assertIn('score', result)
        self.assertIn('tone', result)
        self.assertIn('feedback', result)
        self.assertIn('expected_answer', result)
    
    @patch('services.api_service.requests.post')
    def test_evaluate_answer_code_output_question(self, mock_post):
        """Test evaluation of code output questions"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'output': [{'type': 'message', 'content': [
                {'type': 'output_text', 'text': '{"score": 90, "tone": "Correct analysis", "feedback": "You identified the output correctly", "expected_answer": "Output: 10"}'},
            ]}]
        }
        mock_post.return_value = mock_response
        
        question = "What will be the output of this code?"
        answer = "The output will be 10"
        result = evaluate_answer(question, answer)
        
        self.assertIsInstance(result, dict)
        self.assertIn('score', result)

        payload = mock_post.call_args.kwargs['json']
        self.assertIn('ANALYZE CODE', payload['input'])
        self.assertEqual(mock_post.call_args.args[0], 'https://openrouter.ai/api/v1/responses')

    @patch('services.api_service.requests.post')
    def test_evaluate_answer_prompt_changes_for_programming(self, mock_post):
        """Prompt should mention code solution section for programming questions"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'output': [{'type': 'message', 'content': [
                {'type': 'output_text', 'text': '{"score": 80, "tone": "Solid", "feedback": "Looks good", "expected_answer": "Example"}'},
            ]}]
        }
        mock_post.return_value = mock_response

        question = "Write a function to add two numbers"
        evaluate_answer(question, "def add(a, b): return a + b", 'Hard', 'Software Engineer')

        payload = mock_post.call_args.kwargs['json']
        prompt = payload['input']
        self.assertIn("CANDIDATE'S CODE SOLUTION", prompt)
        self.assertIn('Role: Software Engineer. Difficulty: Hard', prompt)
        self.assertIn('specific, respectful feedback', prompt)
    
    @patch('services.api_service.requests.post')
    def test_evaluate_answer_api_failure(self, mock_post):
        """Test evaluation when API call fails"""
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_post.return_value = mock_response
        
        question = "What is Python?"
        answer = "Python is a programming language"
        result = evaluate_answer(question, answer)
        
        self.assertIsNone(result['score'])
        self.assertEqual(result['tone'], "Not assessed")
    
    @patch('services.api_service.requests.post')
    def test_evaluate_answer_json_decode_error(self, mock_post):
        """Test evaluation when response is not valid JSON"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'output': [{'type': 'message', 'content': [
                {'type': 'output_text', 'text': 'This is not valid JSON'},
            ]}]
        }
        mock_post.return_value = mock_response
        
        question = "Explain polymorphism"
        answer = "Polymorphism allows objects to take multiple forms"
        result = evaluate_answer(question, answer)
        
        self.assertIsNone(result['score'])
        self.assertIn('tone', result)


class TestLocalInterviewQuestions(unittest.TestCase):
    @patch('services.api_service.requests.post')
    def test_draw_uses_local_role_and_difficulty_without_an_api_key(self, mock_post):
        easy = fetch_unique_interview_questions(20, 'Network Engineer', 'Easy')
        seen = interview_question_ids(easy, 'Network Engineer', 'Easy')
        next_easy = fetch_unique_interview_questions(20, 'Network Engineer', 'Easy', seen_ids=seen)
        hard = fetch_unique_interview_questions(20, 'Network Engineer', 'Hard')
        self.assertEqual(len(easy), 20)
        self.assertEqual(len(next_easy), 20)
        self.assertEqual(len(hard), 20)
        self.assertFalse(set(easy) & set(next_easy))
        self.assertFalse(set(easy) & set(hard))
        mock_post.assert_not_called()

    @patch.dict(os.environ, {'OPENROUTER_EVALUATION_API_KEY': '', 'OPENROUTER_EVALUATION_API_KEY2': '', 'OPENROUTER_EVALUATION_API_KEY3': ''})
    @patch('services.api_service.requests.post')
    def test_reference_is_available_without_fabricating_an_evaluation(self, mock_post):
        question, = fetch_unique_interview_questions(1, 'Network Engineer', 'Hard')
        result = evaluate_answer(question, 'A sample answer', 'Hard', 'Network Engineer')
        self.assertIsNone(result['score'])
        self.assertNotEqual(result['expected_answer'], 'Not available')
        mock_post.assert_not_called()


if __name__ == '__main__':
    unittest.main()
