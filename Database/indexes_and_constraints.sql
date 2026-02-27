DROP VIEW IF EXISTS available_opportunities CASCADE;
DROP VIEW IF EXISTS organization_stats CASCADE;
DROP VIEW IF EXISTS volunteer_profiles CASCADE;
DROP VIEW IF EXISTS active_opportunities CASCADE;

-- volunteers
DROP TRIGGER IF EXISTS update_volunteers_updated_at ON volunteers;

-- opportunities
DROP TRIGGER IF EXISTS update_opportunities_updated_at ON opportunities;

-- signups
DROP TRIGGER IF EXISTS validate_signup_date ON signups;
DROP TRIGGER IF EXISTS update_volunteer_count_trigger ON signups;
DROP TRIGGER IF EXISTS update_total_hours_trigger ON signups;

DROP FUNCTION IF EXISTS update_updated_at_column();
DROP FUNCTION IF EXISTS validate_signup_date();
DROP FUNCTION IF EXISTS update_volunteer_count();
DROP FUNCTION IF EXISTS update_total_hours();

-- users
DROP INDEX IF EXISTS idx_users_email;
DROP INDEX IF EXISTS idx_users_user_type;

-- volunteers
DROP INDEX IF EXISTS idx_volunteers_city_state;
DROP INDEX IF EXISTS idx_volunteers_user_id;

-- organizations
DROP INDEX IF EXISTS idx_organizations_city_state;
DROP INDEX IF EXISTS idx_organizations_user_id;

-- opportunities
DROP INDEX IF EXISTS idx_opportunities_city_state;
DROP INDEX IF EXISTS idx_opportunities_start_date;
DROP INDEX IF EXISTS idx_opportunities_status;
DROP INDEX IF EXISTS idx_opportunities_category;
DROP INDEX IF EXISTS idx_opportunities_org_date;

-- signups
DROP INDEX IF EXISTS idx_signups_volunteer;
DROP INDEX IF EXISTS idx_signups_opportunity;
DROP INDEX IF EXISTS idx_signups_status;
DROP INDEX IF EXISTS idx_signups_dates;

-- skills
DROP INDEX IF EXISTS idx_skills_category;
DROP INDEX IF EXISTS idx_skills_name;

-- reviews
DROP INDEX IF EXISTS idx_reviews_reviewee;
DROP INDEX IF EXISTS idx_reviews_opportunity;
DROP INDEX IF EXISTS idx_reviews_rating;



-- PERFORMANCE INDEXES

-- Users table
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_user_type ON users(user_type);

-- Volunteers table
CREATE INDEX idx_volunteers_city_state ON volunteers(city, state);
CREATE INDEX idx_volunteers_user_id ON volunteers(user_id);

-- Organizations table
CREATE INDEX idx_organizations_city_state ON organizations(city, state);
CREATE INDEX idx_organizations_user_id ON organizations(user_id);

-- Opportunities table (most important for search)
CREATE INDEX idx_opportunities_city_state ON opportunities(city, state);
CREATE INDEX idx_opportunities_start_date ON opportunities(start_date);
CREATE INDEX idx_opportunities_status ON opportunities(status);
CREATE INDEX idx_opportunities_category ON opportunities(category_id);
CREATE INDEX idx_opportunities_org_date ON opportunities(organization_id, start_date);

-- Signups table
CREATE INDEX idx_signups_volunteer ON signups(volunteer_id);
CREATE INDEX idx_signups_opportunity ON signups(opportunity_id);
CREATE INDEX idx_signups_status ON signups(status);
CREATE INDEX idx_signups_dates ON signups(signup_date, check_in_time);

-- Skills and Categories
CREATE INDEX idx_skills_category ON skills(category);
CREATE INDEX idx_skills_name ON skills(name);

-- Reviews
CREATE INDEX idx_reviews_reviewee ON reviews(reviewee_id);
CREATE INDEX idx_reviews_opportunity ON reviews(opportunity_id);
CREATE INDEX idx_reviews_rating ON reviews(rating);

-- ADDITIONAL TRIGGERS AND FUNCTIONS

-- Function to update timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Triggers for updated_at
CREATE TRIGGER update_volunteers_updated_at 
    BEFORE UPDATE ON volunteers 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_opportunities_updated_at 
    BEFORE UPDATE ON opportunities 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- TRIGGER FOR SIGNUP DATE VALIDATION
CREATE OR REPLACE FUNCTION check_opportunity_date()
RETURNS TRIGGER AS $$
BEGIN
    -- Check if the opportunity being linked has already started/passed
    IF NEW.opportunity_id IS NOT NULL THEN
        IF EXISTS (
            SELECT 1 FROM opportunities o 
            WHERE o.id = NEW.opportunity_id 
            AND o.start_date < CURRENT_TIMESTAMP - INTERVAL '1 day'
        ) THEN
            RAISE EXCEPTION 'Cannot sign up for an opportunity that started more than a day ago.';
        END IF;
    END IF;
    
    RETURN NEW; -- If logic passes, allow the insert/update
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER validate_signup_date
    BEFORE INSERT OR UPDATE ON signups
    FOR EACH ROW EXECUTE FUNCTION check_opportunity_date();

-- Trigger to update volunteers_registered count automatically
CREATE OR REPLACE FUNCTION update_volunteer_count()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' AND NEW.status IN ('confirmed', 'attended') THEN
        UPDATE opportunities 
        SET volunteers_registered = volunteers_registered + 1
        WHERE id = NEW.opportunity_id;
    ELSIF TG_OP = 'UPDATE' THEN
        -- If status changed to/from confirmed/attended
        IF (OLD.status NOT IN ('confirmed', 'attended') AND NEW.status IN ('confirmed', 'attended')) THEN
            UPDATE opportunities 
            SET volunteers_registered = volunteers_registered + 1
            WHERE id = NEW.opportunity_id;
        ELSIF (OLD.status IN ('confirmed', 'attended') AND NEW.status NOT IN ('confirmed', 'attended')) THEN
            UPDATE opportunities 
            SET volunteers_registered = volunteers_registered - 1
            WHERE id = NEW.opportunity_id;
        END IF;
    ELSIF TG_OP = 'DELETE' AND OLD.status IN ('confirmed', 'attended') THEN
        UPDATE opportunities 
        SET volunteers_registered = volunteers_registered - 1
        WHERE id = OLD.opportunity_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_volunteer_count_trigger
    AFTER INSERT OR UPDATE OR DELETE ON signups
    FOR EACH ROW EXECUTE FUNCTION update_volunteer_count();

-- Trigger to update total_hours_volunteered
CREATE OR REPLACE FUNCTION update_total_hours()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status = 'attended' AND NEW.hours_volunteered IS NOT NULL AND NEW.hours_volunteered > 0 THEN
        UPDATE volunteers 
        SET total_hours_volunteered = total_hours_volunteered + NEW.hours_volunteered
        WHERE id = NEW.volunteer_id;
        
        UPDATE organizations org
        SET total_volunteers_hosted = total_volunteers_hosted + 1
        FROM opportunities opp
        WHERE opp.id = NEW.opportunity_id AND opp.organization_id = org.id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_total_hours_trigger
    AFTER UPDATE ON signups
    FOR EACH ROW EXECUTE FUNCTION update_total_hours();


-- VIEWS FOR REPORTING
-- View for active opportunities
CREATE VIEW active_opportunities AS
SELECT 
    o.id,
    o.title,
    o.description,
    o.city,
    o.state,
    o.start_date,
    o.end_date,
    o.volunteers_needed,
    o.volunteers_registered,
    o.status,
    c.name as category_name,
    org.org_name as organization_name
FROM opportunities o
JOIN categories c ON o.category_id = c.id
JOIN organizations org ON o.organization_id = org.id
WHERE o.status = 'active'
AND o.start_date > CURRENT_TIMESTAMP;

-- View for volunteer profile with skills
CREATE VIEW volunteer_profiles AS
SELECT 
    v.id,
    v.first_name,
    v.last_name,
    v.city,
    v.state,
    v.availability,
    v.total_hours_volunteered,
    u.email,
    string_agg(DISTINCT s.name, ', ') as skills,
    COUNT(DISTINCT sgn.id) as opportunities_completed
FROM volunteers v
JOIN users u ON v.user_id = u.id
LEFT JOIN volunteer_skills vs ON v.id = vs.volunteer_id
LEFT JOIN skills s ON vs.skill_id = s.id
LEFT JOIN signups sgn ON v.id = sgn.volunteer_id AND sgn.status = 'attended'
GROUP BY v.id, u.email;

-- View for organization statistics
CREATE VIEW organization_stats AS
SELECT 
    org.id,
    org.org_name,
    org.city,
    org.state,
    COUNT(DISTINCT o.id) as total_opportunities,
    COUNT(DISTINCT s.volunteer_id) as total_volunteers,
    COALESCE(SUM(s.hours_volunteered), 0) as total_hours_contributed
FROM organizations org
LEFT JOIN opportunities o ON org.id = o.organization_id
LEFT JOIN signups s ON o.id = s.opportunity_id AND s.status = 'attended'
GROUP BY org.id;

-- View for upcoming opportunities with available slots
CREATE VIEW available_opportunities AS
SELECT 
    o.id,
    o.title,
    o.description,
    o.city,
    o.state,
    o.start_date,
    o.end_date,
    (o.volunteers_needed - o.volunteers_registered) as slots_available,
    o.volunteers_needed,
    o.volunteers_registered,
    c.name as category,
    org.org_name,
    org.verified
FROM opportunities o
JOIN categories c ON o.category_id = c.id
JOIN organizations org ON o.organization_id = org.id
WHERE o.status = 'active'
AND o.start_date > CURRENT_TIMESTAMP
AND o.volunteers_registered < o.volunteers_needed
ORDER BY o.start_date;