-- PIKACHU AI — Initial Seed Data
USE `pikachu_ai`;

-- Default owner user
INSERT IGNORE INTO `local_users` (`username`, `display_name`, `role`, `is_active`)
VALUES ('owner', 'PIKACHU AI Owner', 'owner', 1);

-- Weekly Content Rotation Categories (Section 6)
INSERT IGNORE INTO `content_categories` (`slug`, `name_english`, `name_telugu`, `rotation_weekday`, `description`) VALUES
('animal_stories', 'Animal Stories', 'జంతువుల కథలు', 0, 'Friendly animal adventures and teamwork stories'),
('moral_stories', 'Telugu Moral Stories', 'నీతి కథలు', 1, 'Meaningful Telugu moral stories for kids'),
('educational_stories', 'Educational Stories', 'విద్యా కథలు', 2, 'Alphabet, numbers, colors, shapes, fruits and vegetables'),
('funny_cartoons', 'Funny Cartoon Stories', 'సరదా కార్టూన్ కథలు', 3, 'Lighthearted comedy and playful cartoon moments'),
('science_and_nature', 'Science and Nature', 'విజ్ఞానం మరియు ప్రకృతి', 4, 'Birds, nature, and simple science facts for kids'),
('good_habits', 'Good Habits', 'మంచి అలవాట్లు', 5, 'Cleanliness, sharing, kindness, and daily good habits'),
('magical_adventures', 'Magical Adventures', 'మాయా లోకపు సాహసాలు', 6, 'Imaginative, gentle magical adventures and simple puzzles'),
('friendship_stories', 'Friendship Stories', 'స్నేహ కథలు', NULL, 'Stories celebrating friendship and helping others'),
('birds_and_nature', 'Birds and Nature', 'పక్షులు మరియు ప్రకృతి', NULL, 'Stories about birds, trees, and caring for nature'),
('alphabet_learning', 'Alphabet Learning', 'అక్షరమాల', NULL, 'Telugu alphabet fun learning stories'),
('numbers_and_counting', 'Numbers and Counting', 'సంఖ్యలు లెక్కించడం', NULL, 'Counting and basic numbers for young kids'),
('colors_and_shapes', 'Colors and Shapes', 'రంగులు మరియు ఆకారాలు', NULL, 'Learning colors and shapes through play'),
('fruits_and_vegetables', 'Fruits and Vegetables', 'పండ్లు మరియు కూరగాయలు', NULL, 'Healthy fruits and vegetables stories'),
('basic_science_facts', 'Basic Science Facts', 'ప్రాథమిక విజ్ఞాన విషయాలు', NULL, 'Curious everyday science facts for kids'),
('cleanliness', 'Cleanliness', 'పరిశుభ్రత', NULL, 'Keeping surroundings and self clean'),
('sharing_and_kindness', 'Sharing and Kindness', 'పంచుకోవడం మరియు దయ', NULL, 'Kindness and sharing with friends'),
('simple_puzzles', 'Simple Puzzles', 'చిన్న పజిల్స్', NULL, 'Fun riddles and simple thinking puzzles');

-- Default App Settings
INSERT IGNORE INTO `app_settings` (`setting_key`, `setting_value`, `description`) VALUES
('general', JSON_OBJECT(
  'app_name', 'PIKACHU AI',
  'language', 'te-IN',
  'timezone', 'Asia/Kolkata',
  'publish_hour', 7,
  'publish_minute', 0,
  'late_publish_policy', 'require_approval',
  'emergency_paused', false,
  'automation_enabled', false
), 'Core application configuration'),
('hardware', JSON_OBJECT(
  'profile', 'auto',
  'render_mode', 'cpu_procedural',
  'comfyui_enabled', false,
  'ollama_model', 'qwen3:4b'
), 'Hardware and AI optimization profile'),
('voice_and_subtitles', JSON_OBJECT(
  'tts_provider', 'auto',
  'voice_gender', 'female',
  'narration_speed', 0.95,
  'subtitle_font', 'Nirmala UI',
  'subtitle_font_size', 46,
  'subtitle_position', 'bottom'
), 'Telugu narration and subtitle defaults'),
('notifications', JSON_OBJECT(
  'desktop_enabled', true,
  'notify_on_story', true,
  'notify_on_video', true,
  'notify_on_approval', true,
  'notify_on_publish', true,
  'notify_on_comments', true,
  'notify_on_errors', true
), 'Windows desktop notification preferences');

-- Default Automation Tasks (Section 19)
INSERT IGNORE INTO `automation_tasks` (`task_key`, `task_name`, `cron_expression`, `timezone`, `is_enabled`) VALUES
('daily_topic_select', 'Select Daily Kids Topic', '0 18 * * *', 'Asia/Kolkata', 1),
('daily_story_storyboard', 'Generate Telugu Story & Storyboard', '10 18 * * *', 'Asia/Kolkata', 1),
('daily_assets_voice', 'Generate Characters, Animation & Telugu Voice', '20 18 * * *', 'Asia/Kolkata', 1),
('daily_video_render', 'Render 45s Vertical MP4 Video', '0 19 * * *', 'Asia/Kolkata', 1),
('daily_safety_check', 'Technical Validation & Child Safety Check', '30 19 * * *', 'Asia/Kolkata', 1),
('daily_approval_notify', 'Notify Owner for Video Approval', '0 20 * * *', 'Asia/Kolkata', 1),
('daily_publish_7am', 'Publish Approved Video (7:00 AM IST)', '0 7 * * *', 'Asia/Kolkata', 1),
('daily_analytics', 'Collect Daily YouTube Analytics', '0 21 * * *', 'Asia/Kolkata', 1),
('weekly_report', 'Generate Weekly Report (Sunday)', '30 21 * * 0', 'Asia/Kolkata', 1),
('monthly_report', 'Generate Monthly Report (1st of Month)', '0 22 1 * *', 'Asia/Kolkata', 1);

-- Default Original Characters (Section 8)
INSERT IGNORE INTO `characters` (`character_id`, `name`, `name_telugu`, `species`, `personality`, `color_palette`, `generation_seed`, `expressions`, `license_info`) VALUES
('char_bunny_chintu', 'Chintu Bunny', 'చింటూ కుందేలు', 'bunny', 'curious, kind, cheerful', JSON_OBJECT('primary', '#FFF5E4', 'secondary', '#FFB6C1', 'accent', '#FF6B6B', 'outline', '#4A3B32'), 101, JSON_ARRAY('happy', 'excited', 'surprised', 'thinking', 'sad', 'talking'), 'Original PIKACHU AI Procedural SVG Asset (Owned)'),
('char_elephant_gajju', 'Gajju Elephant', 'గజ్జు ఏనుగు', 'baby_elephant', 'gentle, helpful, wise', JSON_OBJECT('primary', '#8ECAE6', 'secondary', '#BDE0FE', 'accent', '#FFB703', 'outline', '#2B3A42'), 202, JSON_ARRAY('happy', 'excited', 'surprised', 'thinking', 'sad', 'talking'), 'Original PIKACHU AI Procedural SVG Asset (Owned)'),
('char_monkey_mantu', 'Mantu Monkey', 'మంటూ కోతి', 'little_monkey', 'playful, funny, energetic', JSON_OBJECT('primary', '#C68B59', 'secondary', '#F3D5B5', 'accent', '#FB8500', 'outline', '#3D2616'), 303, JSON_ARRAY('happy', 'excited', 'surprised', 'thinking', 'sad', 'talking'), 'Original PIKACHU AI Procedural SVG Asset (Owned)'),
('char_parrot_chilaka', 'Chilaka Parrot', 'చిలకమ్మ', 'colorful_parrot', 'talkative, bright, friendly', JSON_OBJECT('primary', '#52B788', 'secondary', '#FFD166', 'accent', '#EF476F', 'outline', '#1B4332'), 404, JSON_ARRAY('happy', 'excited', 'surprised', 'thinking', 'sad', 'talking'), 'Original PIKACHU AI Procedural SVG Asset (Owned)');
