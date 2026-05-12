"""
SQLAlchemy Core Table references extracted from the ORM metadata.

Services written with Core-style queries (select/insert/update on Table objects)
import from here. The ORM models in orm_models.py remain the canonical schema
definition; this module simply exposes the underlying Table objects that
SQLAlchemy builds from those ORM classes.

Import the ORM models first to register them against Base.metadata,
then expose their __table__ attributes under well-known names.
"""

# Importing ORM models registers all Table objects onto Base.metadata
from shared.db.orm_models import (  # noqa: F401
    AccountabilityRecordORM,
    ConversationSessionORM,
    GroceryCartORM,
    MemoryRecordORM,
    MealLogORM,
    NutritionGoalORM,
    ReminderScheduleORM,
    UserORM,
    UserPreferencesORM,
    UserProfileORM,
)

# Expose Core Table objects for direct Core-style queries
users_table = UserORM.__table__
user_profiles_table = UserProfileORM.__table__
user_preferences_table = UserPreferencesORM.__table__
nutrition_goals_table = NutritionGoalORM.__table__
meal_logs_table = MealLogORM.__table__
reminder_schedules_table = ReminderScheduleORM.__table__
accountability_records_table = AccountabilityRecordORM.__table__
adherence_records_table = AccountabilityRecordORM.__table__  # alias used by analytics router
grocery_carts_table = GroceryCartORM.__table__
conversation_sessions_table = ConversationSessionORM.__table__
memory_records_table = MemoryRecordORM.__table__
