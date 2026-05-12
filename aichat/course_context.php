<?php
/**
 * Moodle AI Assistant — course_context.php
 * Location: /var/www/html/testlms/aichat/course_context.php
 * 
 * Bootstraps Moodle config to pull live course data from the DB.
 * Token-gated — only called internally by api.php.
 */

define('INTERNAL_TOKEN', 'x7kP9mQ2rT');  // Must match api.php + chatbot.js
define('MOODLE_ROOT',    '/var/www/html/testlms');

header('Content-Type: application/json');

// ── TOKEN GATE ───────────────────────────────────────────────────────────────
$token     = $_GET['token']     ?? $_POST['token']     ?? '';
$course_id = (int)($_GET['course_id'] ?? $_POST['course_id'] ?? 0);

if ($token !== INTERNAL_TOKEN) {
    http_response_code(403);
    echo json_encode(['error' => 'Forbidden']);
    exit;
}

if ($course_id <= 0) {
    http_response_code(400);
    echo json_encode(['error' => 'Invalid course_id']);
    exit;
}

// ── LOAD MOODLE CONFIG ───────────────────────────────────────────────────────
$cfg_path = MOODLE_ROOT . '/config.php';
if (!file_exists($cfg_path)) {
    echo json_encode(['error' => 'Moodle config.php not found at ' . $cfg_path]);
    exit;
}

// We only need the DB credentials from config.php — parse them without
// fully bootstrapping Moodle (which would be too slow / conflicting).
$cfg_content = file_get_contents($cfg_path);

// Extract DB connection params via regex
preg_match('/\$CFG->dbhost\s*=\s*[\'"]([^\'"]+)[\'"]/', $cfg_content, $m); $dbhost   = $m[1] ?? 'localhost';
preg_match('/\$CFG->dbname\s*=\s*[\'"]([^\'"]+)[\'"]/', $cfg_content, $m); $dbname   = $m[1] ?? '';
preg_match('/\$CFG->dbuser\s*=\s*[\'"]([^\'"]+)[\'"]/', $cfg_content, $m); $dbuser   = $m[1] ?? '';
preg_match('/\$CFG->dbpass\s*=\s*[\'"]([^\'"]+)[\'"]/', $cfg_content, $m); $dbpass   = $m[1] ?? '';
preg_match('/\$CFG->prefix\s*=\s*[\'"]([^\'"]+)[\'"]/', $cfg_content, $m); $prefix   = $m[1] ?? 'mdl_';

if (!$dbname || !$dbuser) {
    echo json_encode(['error' => 'Could not parse Moodle DB credentials']);
    exit;
}

// ── DB CONNECTION ────────────────────────────────────────────────────────────
try {
    $pdo = new PDO(
        "mysql:host={$dbhost};dbname={$dbname};charset=utf8mb4",
        $dbuser, $dbpass,
        [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION, PDO::ATTR_TIMEOUT => 5]
    );
} catch (PDOException $e) {
    echo json_encode(['error' => 'DB connection failed: ' . $e->getMessage()]);
    exit;
}

// ── FETCH COURSE INFO ────────────────────────────────────────────────────────
try {
    // Course basic info
    $stmt = $pdo->prepare("SELECT id, fullname, shortname, summary FROM {$prefix}course WHERE id = ? LIMIT 1");
    $stmt->execute([$course_id]);
    $course = $stmt->fetch(PDO::FETCH_ASSOC);

    if (!$course) {
        echo json_encode(['error' => "Course {$course_id} not found"]);
        exit;
    }

    // Strip HTML from summary
    $summary = strip_tags(html_entity_decode($course['summary'] ?? '', ENT_QUOTES));
    $summary = trim(preg_replace('/\s+/', ' ', $summary));

    // Course sections
    $stmt = $pdo->prepare(
        "SELECT id, section, name, summary FROM {$prefix}course_sections
         WHERE course = ? AND visible = 1 ORDER BY section ASC LIMIT 20"
    );
    $stmt->execute([$course_id]);
    $sections = $stmt->fetchAll(PDO::FETCH_ASSOC);

    // Course modules (activities/resources)
    $stmt = $pdo->prepare(
        "SELECT cm.id, cm.section, m.name AS module_type, cm.instance,
                cm.visible, cm.completion
         FROM {$prefix}course_modules cm
         JOIN {$prefix}modules m ON m.id = cm.module
         WHERE cm.course = ? AND cm.visible = 1
         ORDER BY cm.section, cm.id ASC LIMIT 100"
    );
    $stmt->execute([$course_id]);
    $modules_raw = $stmt->fetchAll(PDO::FETCH_ASSOC);

    // Get activity names for common module types
    $activity_names = [];
    $type_groups = [];
    foreach ($modules_raw as $mod) {
        $type_groups[$mod['module_type']][] = $mod['instance'];
    }

    foreach ($type_groups as $type => $ids) {
        // Only fetch name for common named modules
        $allowed = ['assign','quiz','forum','resource','page','url','label','folder','book','lesson','scorm','choice','workshop','data','glossary','survey'];
        if (!in_array($type, $allowed)) continue;
        $table = $prefix . $type;
        $placeholders = implode(',', array_fill(0, count($ids), '?'));
        try {
            $s = $pdo->prepare("SELECT id, name FROM {$table} WHERE id IN ({$placeholders})");
            $s->execute($ids);
            foreach ($s->fetchAll(PDO::FETCH_ASSOC) as $row) {
                $activity_names[$type . '_' . $row['id']] = $row['name'];
            }
        } catch (Exception $e) {
            // table may not exist — skip
        }
    }

    // ── BUILD CONTEXT TEXT ─────────────────────────────────────────────────
    $lines   = [];
    $lines[] = "== Course: {$course['fullname']} ({$course['shortname']}) ==";
    if ($summary) $lines[] = "Summary: " . mb_substr($summary, 0, 300);
    $lines[] = "";

    // Map modules to sections
    $by_section = [];
    foreach ($modules_raw as $mod) {
        $by_section[$mod['section']][] = $mod;
    }

    foreach ($sections as $sec) {
        $sec_name = trim($sec['name'] ?? '');
        $sec_sum  = strip_tags(html_entity_decode($sec['summary'] ?? '', ENT_QUOTES));
        $sec_sum  = trim(preg_replace('/\s+/', ' ', $sec_sum));

        if (!$sec_name && !$sec_sum && empty($by_section[$sec['section']])) continue;

        $lines[] = "=== Section " . $sec['section'] . ($sec_name ? ": {$sec_name}" : '') . " ===";
        if ($sec_sum) $lines[] = mb_substr($sec_sum, 0, 200);

        foreach ($by_section[$sec['section']] ?? [] as $mod) {
            $key  = $mod['module_type'] . '_' . $mod['instance'];
            $name = $activity_names[$key] ?? "({$mod['module_type']})";
            $icon = get_icon($mod['module_type']);
            $lines[] = "  {$icon} [{$mod['module_type']}] {$name}";
        }
        $lines[] = "";
    }

    $context_text = implode("\n", $lines);

    echo json_encode([
        'ok'           => true,
        'course_name'  => $course['fullname'],
        'context_text' => $context_text
    ]);

} catch (PDOException $e) {
    echo json_encode(['error' => 'DB query failed: ' . $e->getMessage()]);
}

function get_icon(string $type): string {
    $icons = [
        'assign'   => '📋',
        'quiz'     => '📝',
        'forum'    => '💬',
        'resource' => '📄',
        'page'     => '📃',
        'url'      => '🔗',
        'label'    => '🏷️',
        'folder'   => '📁',
        'book'     => '📚',
        'lesson'   => '🎯',
        'scorm'    => '📦',
        'choice'   => '🗳️',
        'workshop' => '🔧',
        'glossary' => '📖',
        'survey'   => '📊',
        'chat'     => '💭',
        'bigbluebuttonbn' => '🎥',
        'zoom'     => '📹',
    ];
    return $icons[$type] ?? '⚙️';
}
?>
