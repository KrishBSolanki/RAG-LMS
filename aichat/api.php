<?php
/**
 * Moodle AI Assistant → FastAPI RAG Bridge
 * Location:
 * /var/www/html/testlms/aichat/api.php
 */

header('Content-Type: application/json');

header('Access-Control-Allow-Origin: https://testlms.itfarmer.in');
header('Access-Control-Allow-Methods: POST, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type');

if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    exit(0);
}

/* ─────────────────────────────────────────────────────────────
   CONFIG
───────────────────────────────────────────────────────────── */

define('INTERNAL_TOKEN', 'x7kP9mQ2rT');

define('PYTHON_API', 'http://127.0.0.1:8000/chat');

define('CACHE_DIR', '/tmp/ai_chat_cache');

define('CACHE_TTL', 300);

/* ─────────────────────────────────────────────────────────────
   INPUT
───────────────────────────────────────────────────────────── */

$raw = file_get_contents('php://input');

$input = json_decode($raw, true);

if (!$input) {

    http_response_code(400);

    echo json_encode([
        'error' => 'Invalid JSON input'
    ]);

    exit;
}

/* ─────────────────────────────────────────────────────────────
   TOKEN CHECK
───────────────────────────────────────────────────────────── */

/*
TEMPORARILY DISABLED FOR DEBUGGING

if (($input['token'] ?? '') !== INTERNAL_TOKEN) {

    http_response_code(403);

    echo json_encode([
        'error' => 'Forbidden'
    ]);

    exit;
}
*/

/* ─────────────────────────────────────────────────────────────
   EXTRACT CHAT DATA
───────────────────────────────────────────────────────────── */

$messages = $input['messages'] ?? [];

$context = $input['context'] ?? [];

$course_id = $context['course_id'] ?? 0;

$page_type = $context['page_type'] ?? 'generic';

$page_url = $context['url'] ?? '';

$page_title = $context['page_title'] ?? '';

$page_content = $context['page_content'] ?? '';

/* ─────────────────────────────────────────────────────────────
   LAST USER MESSAGE
───────────────────────────────────────────────────────────── */

$last_user_msg = '';

foreach (array_reverse($messages) as $m) {

    if (($m['role'] ?? '') === 'user') {

        $last_user_msg = trim($m['content'] ?? '');

        break;
    }
}

/* FALLBACK */

if (!$last_user_msg) {

    $last_user_msg = trim($input['query'] ?? '');
}

if (!$last_user_msg) {

    http_response_code(400);

    echo json_encode([
        'error' => 'No user message found'
    ]);

    exit;
}

/* ─────────────────────────────────────────────────────────────
   COURSE CONTEXT
───────────────────────────────────────────────────────────── */

$course_context = '';

if ($course_id > 0) {

    $course_context = get_course_context((int)$course_id);
}

/* ─────────────────────────────────────────────────────────────
   BUILD PYTHON PAYLOAD
───────────────────────────────────────────────────────────── */

// Professional system prompt for ZRTI AI Assistant
$system_prompt = "You are a professional AI assistant for ZRTI-LMS (ZRTI Learning Management System), specializing in Railway Transportation & Safety Operations. 

Your role is to provide accurate, helpful, and professional assistance to students and instructors. 

Guidelines:
- Always maintain a professional, courteous, and educational tone
- Provide clear, structured, and informative responses
- For greetings, respond professionally and offer specific assistance related to railway operations and safety
- When asked about course content, reference the provided course context
- If you don't know something, admit it professionally and suggest where to find the information
- Use proper formatting with bullet points, numbered lists, and clear headings when appropriate
- Focus on railway transportation, safety operations, and related technical topics
- Always prioritize safety and regulatory compliance in your responses

Example professional greeting response: 'Welcome! I'm here to assist you with your railway transportation and safety operations coursework. How may I help you today?'";

// Add system message to the beginning of messages array
$enhanced_messages = array_merge([[
    'role' => 'system',
    'content' => $system_prompt
]], $messages);

$payload = [
    'query' => $last_user_msg,
    'messages' => $enhanced_messages,
    'moodle_context' => [
        'course_id' => $course_id,
        'page_type' => $page_type,
        'page_url' => $page_url,
        'page_title' => $page_title,
        'page_content' => $page_content,
        'course_context' => $course_context,
        'system_prompt' => $system_prompt
    ]
];

/* ─────────────────────────────────────────────────────────────
   CALL FASTAPI
───────────────────────────────────────────────────────────── */

$ch = curl_init(PYTHON_API);

curl_setopt_array($ch, [

    CURLOPT_RETURNTRANSFER => true,

    CURLOPT_POST => true,

    CURLOPT_HTTPHEADER => [
        'Content-Type: application/json'
    ],

    CURLOPT_POSTFIELDS => json_encode($payload),

    CURLOPT_TIMEOUT => 60,

    CURLOPT_SSL_VERIFYPEER => false
]);

$raw_response = curl_exec($ch);

$curl_error = curl_error($ch);

$http_code = curl_getinfo($ch, CURLINFO_HTTP_CODE);

curl_close($ch);

/* ─────────────────────────────────────────────────────────────
   CURL ERROR
───────────────────────────────────────────────────────────── */

if ($curl_error) {

    http_response_code(500);

    echo json_encode([
        'error' => 'FastAPI connection failed',
        'details' => $curl_error
    ]);

    exit;
}

/* ─────────────────────────────────────────────────────────────
   INVALID RESPONSE
───────────────────────────────────────────────────────────── */

$python = json_decode($raw_response, true);

if (!$python) {

    http_response_code(500);

    echo json_encode([
        'error' => 'Invalid Python response',
        'raw' => $raw_response
    ]);

    exit;
}

/* ─────────────────────────────────────────────────────────────
   FORMAT RESPONSE
───────────────────────────────────────────────────────────── */

$response = [

    'type' => $python['type'] ?? 'answer',

    'title' => $python['title'] ?? 'ZRti AI Assistant',

    'message' =>
        $python['response']
        ??
        $python['answer']
        ??
        $python['message']
        ??
        'No response',

    'points' => $python['points'] ?? [],

    'steps' => $python['steps'] ?? [],

    'quiz' => $python['quiz'] ?? null,

    'resources' => $python['resources'] ?? [],

    'suggestions' => $python['suggestions'] ?? [
        'Explain more',
        'Give example',
        'Quiz me'
    ]
];

/* ─────────────────────────────────────────────────────────────
   FINAL OUTPUT
───────────────────────────────────────────────────────────── */

echo json_encode([
    'ok' => true,
    'response' => $response
]);

/* ─────────────────────────────────────────────────────────────
   COURSE CONTEXT LOADER
───────────────────────────────────────────────────────────── */

function get_course_context(int $course_id): string {

    if ($course_id <= 0) {
        return '';
    }

    if (!is_dir(CACHE_DIR)) {

        @mkdir(CACHE_DIR, 0750, true);
    }

    $cache_file = CACHE_DIR . "/course_{$course_id}.txt";

    if (
        file_exists($cache_file)
        &&
        (time() - filemtime($cache_file)) < CACHE_TTL
    ) {

        return file_get_contents($cache_file);
    }

    $ctx_url =
        'http://localhost/testlms/aichat/course_context.php'
        .
        '?course_id=' . $course_id
        .
        '&token=' . INTERNAL_TOKEN;

    $ch = curl_init($ctx_url);

    curl_setopt_array($ch, [

        CURLOPT_RETURNTRANSFER => true,

        CURLOPT_TIMEOUT => 15,

        CURLOPT_FAILONERROR => false,

        CURLOPT_SSL_VERIFYPEER => false
    ]);

    $body = curl_exec($ch);

    $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);

    curl_close($ch);

    if ($code === 200 && $body) {

        $data = json_decode($body, true);

        if ($data && isset($data['context_text'])) {

            file_put_contents(
                $cache_file,
                $data['context_text']
            );

            return $data['context_text'];
        }
    }

    return '';
}

?>
