import sqlite3
import logging
from datetime import datetime
from typing import List, Dict, Optional, Tuple

logger = logging.getLogger(__name__)

class Database:
    def __init__(self, db_name: str = "dating_bot.db"):
        self.db_name = db_name
        self.init_db()

    def get_connection(self):
        return sqlite3.connect(self.db_name)

    def init_db(self):
        """Initialize database with required tables"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT NOT NULL,
                mobile_number TEXT NOT NULL,
                age INTEGER NOT NULL,
                date_of_birth TEXT NOT NULL,
                gender TEXT NOT NULL,
                profile_photo TEXT,
                bio TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT TRUE
            )
        ''')

        # Likes table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS likes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                liked_user_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id),
                FOREIGN KEY (liked_user_id) REFERENCES users (user_id),
                UNIQUE(user_id, liked_user_id)
            )
        ''')

        # Dislikes table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS dislikes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                disliked_user_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id),
                FOREIGN KEY (disliked_user_id) REFERENCES users (user_id),
                UNIQUE(user_id, disliked_user_id)
            )
        ''')

        # Matches table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS matches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user1_id INTEGER NOT NULL,
                user2_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT TRUE,
                FOREIGN KEY (user1_id) REFERENCES users (user_id),
                FOREIGN KEY (user2_id) REFERENCES users (user_id),
                UNIQUE(user1_id, user2_id)
            )
        ''')

        # Chat sessions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS chat_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                match_id INTEGER NOT NULL,
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (match_id) REFERENCES matches (id)
            )
        ''')

        conn.commit()
        conn.close()
        logger.info("Database initialized successfully")

    def add_user(self, user_data: Dict) -> bool:
        """Add new user to database"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO users 
                (user_id, username, full_name, mobile_number, age, date_of_birth, gender, profile_photo, bio)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                user_data['user_id'],
                user_data.get('username'),
                user_data['full_name'],
                user_data['mobile_number'],
                user_data['age'],
                user_data['date_of_birth'],
                user_data['gender'],
                user_data.get('profile_photo'),
                user_data.get('bio', '')
            ))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error adding user: {e}")
            return False

    def get_user(self, user_id: int) -> Optional[Dict]:
        """Get user by user_id"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
            user = cursor.fetchone()
            conn.close()
            
            if user:
                return {
                    'user_id': user[0],
                    'username': user[1],
                    'full_name': user[2],
                    'mobile_number': user[3],
                    'age': user[4],
                    'date_of_birth': user[5],
                    'gender': user[6],
                    'profile_photo': user[7],
                    'bio': user[8],
                    'created_at': user[9],
                    'is_active': user[10]
                }
            return None
        except Exception as e:
            logger.error(f"Error getting user: {e}")
            return None

    def add_like(self, user_id: int, liked_user_id: int) -> bool:
        """Add like between users"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO likes (user_id, liked_user_id) 
                VALUES (?, ?)
            ''', (user_id, liked_user_id))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error adding like: {e}")
            return False

    def check_match(self, user1_id: int, user2_id: int) -> bool:
        """Check if both users like each other"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT 1 FROM likes 
                WHERE user_id = ? AND liked_user_id = ?
            ''', (user2_id, user1_id))
            
            match_exists = cursor.fetchone() is not None
            conn.close()
            return match_exists
        except Exception as e:
            logger.error(f"Error checking match: {e}")
            return False

    def create_match(self, user1_id: int, user2_id: int) -> bool:
        """Create a match between two users"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Insert match (ensure consistent ordering)
            user1, user2 = sorted([user1_id, user2_id])
            cursor.execute('''
                INSERT INTO matches (user1_id, user2_id) 
                VALUES (?, ?)
            ''', (user1, user2))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error creating match: {e}")
            return False

    def get_potential_matches(self, user_id: int, limit: int = 5) -> List[Dict]:
        """Get potential matches for user (opposite gender, not liked/disliked)"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Get user's gender
            cursor.execute('SELECT gender FROM users WHERE user_id = ?', (user_id,))
            user_gender = cursor.fetchone()
            if not user_gender:
                return []
            
            user_gender = user_gender[0]
            opposite_gender = 'Female' if user_gender == 'Male' else 'Male'
            
            cursor.execute('''
                SELECT u.* FROM users u
                WHERE u.gender = ? 
                AND u.user_id != ?
                AND u.user_id NOT IN (
                    SELECT liked_user_id FROM likes WHERE user_id = ?
                    UNION
                    SELECT disliked_user_id FROM dislikes WHERE user_id = ?
                )
                AND u.is_active = TRUE
                LIMIT ?
            ''', (opposite_gender, user_id, user_id, user_id, limit))
            
            users = cursor.fetchall()
            conn.close()
            
            return [{
                'user_id': user[0],
                'username': user[1],
                'full_name': user[2],
                'mobile_number': user[3],
                'age': user[4],
                'date_of_birth': user[5],
                'gender': user[6],
                'profile_photo': user[7],
                'bio': user[8]
            } for user in users]
        except Exception as e:
            logger.error(f"Error getting potential matches: {e}")
            return []

    def search_users(self, query: str) -> List[Dict]:
        """Search users by name or mobile number"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            search_term = f"%{query}%"
            cursor.execute('''
                SELECT * FROM users 
                WHERE (full_name LIKE ? OR mobile_number LIKE ?) 
                AND is_active = TRUE
                LIMIT 10
            ''', (search_term, search_term))
            
            users = cursor.fetchall()
            conn.close()
            
            return [{
                'user_id': user[0],
                'username': user[1],
                'full_name': user[2],
                'mobile_number': user[3],
                'age': user[4],
                'date_of_birth': user[5],
                'gender': user[6],
                'profile_photo': user[7],
                'bio': user[8]
            } for user in users]
        except Exception as e:
            logger.error(f"Error searching users: {e}")
            return []

    def get_all_users(self) -> List[Dict]:
        """Get all registered users"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM users WHERE is_active = TRUE')
            users = cursor.fetchall()
            conn.close()
            
            return [{
                'user_id': user[0],
                'username': user[1],
                'full_name': user[2],
                'mobile_number': user[3],
                'age': user[4],
                'date_of_birth': user[5],
                'gender': user[6],
                'profile_photo': user[7],
                'bio': user[8],
                'created_at': user[9]
            } for user in users]
        except Exception as e:
            logger.error(f"Error getting all users: {e}")
            return []

    def get_user_matches(self, user_id: int) -> List[Dict]:
        """Get all matches for a user"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT u.*, m.id as match_id FROM matches m
                JOIN users u ON (u.user_id = m.user1_id OR u.user_id = m.user2_id)
                WHERE (m.user1_id = ? OR m.user2_id = ?) 
                AND u.user_id != ?
                AND m.is_active = TRUE
            ''', (user_id, user_id, user_id))
            
            matches = cursor.fetchall()
            conn.close()
            
            return [{
                'user_id': match[0],
                'username': match[1],
                'full_name': match[2],
                'mobile_number': match[3],
                'age': match[4],
                'date_of_birth': match[5],
                'gender': match[6],
                'profile_photo': match[7],
                'bio': match[8],
                'match_id': match[11]
            } for match in matches]
        except Exception as e:
            logger.error(f"Error getting user matches: {e}")
            return []
