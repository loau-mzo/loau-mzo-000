import unittest
from unittest.mock import Mock, patch, AsyncMock
import asyncio

# Mock the database before importing other modules
import sys
sys.modules['database'] = Mock()

import database as db
from admin_manager import add_admin, view_admins, remove_admin
from ban_manager import ban_user, view_banned_users, unban_user

def async_test(f):
    def wrapper(*args, **kwargs):
        asyncio.run(f(*args, **kwargs))
    return wrapper

class TestAdminFunctions(unittest.TestCase):

    @patch('utils_validators.db.is_admin', new_callable=AsyncMock, return_value=True)
    @async_test
    async def test_add_admin(self, mock_is_admin):
        update = AsyncMock()
        context = AsyncMock()
        update.message.text = "12345"
        update.effective_user.id = 98765

        await add_admin(update, context)

        self.assertEqual(context.application.run_in_executor.call_count, 1)
        context.application.run_in_executor.assert_called_with(None, db.add_admin, 12345, 98765)
        update.message.reply_text.assert_awaited_once_with("✅ تم إضافة المستخدم 12345 كأدمن جديد بنجاح.")

    @patch('utils_validators.db.is_admin', new_callable=AsyncMock, return_value=True)
    @async_test
    async def test_view_admins(self, mock_is_admin):
        update = AsyncMock()
        context = AsyncMock()
        # The decorator is mocked, so run_in_executor is only called once for get_admins
        context.application.run_in_executor.return_value = [{'user_id': 12345, 'username': 'testuser'}]

        await view_admins(update, context)

        context.application.run_in_executor.assert_called_once_with(None, db.get_admins)
        update.callback_query.edit_message_text.assert_awaited_once()

    @patch('utils_validators.db.is_admin', new_callable=AsyncMock, return_value=True)
    @patch('admin_manager.view_admins', new_callable=AsyncMock)
    @async_test
    async def test_remove_admin(self, mock_view_admins, mock_is_admin):
        update = AsyncMock()
        context = AsyncMock()
        update.callback_query.data = "remove_admin_12345"
        update.effective_user.id = 98765
        context.application.run_in_executor.side_effect = [True, True]

        await remove_admin(update, context)

        self.assertEqual(context.application.run_in_executor.call_count, 1)
        context.application.run_in_executor.assert_called_with(None, db.remove_admin, 12345)
        update.callback_query.answer.assert_awaited_once_with("✅ تم إزالة الأدمن بنجاح.", show_alert=True)
        mock_view_admins.assert_awaited_once_with(update, context)


class TestBanFunctions(unittest.TestCase):

    @patch('utils_validators.db.is_admin', new_callable=AsyncMock, return_value=True)
    @async_test
    async def test_ban_user(self, mock_is_admin):
        update = AsyncMock()
        context = AsyncMock()
        update.message.text = "54321"
        update.effective_user.id = 98765
        context.application.run_in_executor.side_effect = [True, True]

        await ban_user(update, context)

        self.assertEqual(context.application.run_in_executor.call_count, 1)
        context.application.run_in_executor.assert_called_with(None, db.ban_user, 54321)
        update.message.reply_text.assert_awaited_once_with("✅ تم حظر المستخدم 54321 بنجاح.")

    @patch('utils_validators.db.is_admin', new_callable=AsyncMock, return_value=True)
    @async_test
    async def test_view_banned_users(self, mock_is_admin):
        update = AsyncMock()
        context = AsyncMock()
        context.application.run_in_executor.return_value = [{'user_id': 54321, 'username': 'banneduser'}]

        await view_banned_users(update, context)

        context.application.run_in_executor.assert_called_once_with(None, db.get_banned_users)
        update.callback_query.edit_message_text.assert_awaited_once()

    @patch('utils_validators.db.is_admin', new_callable=AsyncMock, return_value=True)
    @patch('ban_manager.view_banned_users', new_callable=AsyncMock)
    @async_test
    async def test_unban_user(self, mock_view_banned_users, mock_is_admin):
        update = AsyncMock()
        context = AsyncMock()
        update.callback_query.data = "unban_user_54321"
        context.application.run_in_executor.side_effect = [True, True]

        await unban_user(update, context)

        self.assertEqual(context.application.run_in_executor.call_count, 1)
        context.application.run_in_executor.assert_called_with(None, db.unban_user, 54321)
        update.callback_query.answer.assert_awaited_once_with("✅ تم رفع الحظر عن المستخدم بنجاح.", show_alert=True)
        mock_view_banned_users.assert_awaited_once_with(update, context)

if __name__ == '__main__':
    unittest.main()
