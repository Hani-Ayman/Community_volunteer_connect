-- ==========================================================
-- REVISED SAMPLE DATA (CLEAN SLATE VERSION)
-- ==========================================================


-- 1. CLEAN EXISTING DATA & RESET AUTO-INCREMENT COUNTERS
-- Using TRUNCATE with RESTART IDENTITY clears the tables and makes IDs start at 1 again.
TRUNCATE users, categories, skills, volunteers, organizations, volunteer_skills, opportunities, signups, reviews RESTART IDENTITY CASCADE;

-- 2. SEED CATEGORIES
INSERT INTO categories (name, description, icon_class) VALUES
('Environment', 'Protecting our planet.', 'fa-leaf'),
('Education', 'Tutoring and literacy.', 'fa-book'),
('Food Security', 'Helping at food banks.', 'fa-utensils');

-- 3. SEED SKILLS
INSERT INTO skills (name, category, description) VALUES
('Gardening', 'Environment', 'Planting urban gardens.'),
('Tutoring', 'Education', 'Academic support.'),
('Cooking', 'Food Security', 'Meal prep.');

-- 4. SEED USERS (Passwords are 'password123')
INSERT INTO users (email, password_hash, user_type) VALUES
('admin@connect.org', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'admin'),
('jdoe@volunteer.com', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'volunteer'),
('contact@greenearth.org', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'organization');

-- 5. SEED VOLUNTEERS (jdoe@volunteer.com is user_id 2)
INSERT INTO volunteers (user_id, first_name, last_name, phone, date_of_birth, city, state, zip_code) VALUES
(2, 'John', 'Doe', '5551234567', '1995-05-15', 'New York', 'NY', '10001');

-- 6. SEED ORGANIZATIONS (contact@greenearth.org is user_id 3)
INSERT INTO organizations (user_id, org_name, address, city, state, zip_code, verified) VALUES
(3, 'Green Earth Initiative', '123 Pine St', 'New York', 'NY', '10001', TRUE);

-- 7. SEED VOLUNTEER SKILLS (volunteer 1 + skill 1)
INSERT INTO volunteer_skills (volunteer_id, skill_id, proficiency_level, years_experience) VALUES
(1, 1, 'advanced', 5);

-- 8. SEED OPPORTUNITIES (Fixed: Added 'address' column)
INSERT INTO opportunities (organization_id, title, description, category_id, address, city, state, start_date, end_date, volunteers_needed) VALUES
(1, 'Central Park Cleanup', 'Picking up litter.', 1, '72nd St Entrance', 'New York', 'NY', CURRENT_TIMESTAMP + INTERVAL '7 days', CURRENT_TIMESTAMP + INTERVAL '7 days 4 hours', 10);

-- 9. SEED SIGNUPS (Volunteer 1 joins Opportunity 1)
INSERT INTO signups (volunteer_id, opportunity_id, status) VALUES
(1, 1, 'confirmed');
