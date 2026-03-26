"""
Subscription Management Service
نظام إدارة الاشتراكات والدفع
"""

import stripe
import os
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

# تهيئة Stripe
stripe.api_key = os.getenv('STRIPE_SECRET_KEY', '')

# خطط الاشتراك
SUBSCRIPTION_PLANS = {
    'free': {
        'name': 'Free Clearance',
        'price_monthly': 0,
        'price_yearly': 0,
        'features': {
            '3d_globe': True,
            'military_tracking': True,
            'pulse_feed_24h': True,
            'market_overview': True,
            'ai_digest': False,
            'operator_chat': False,
            'unlimited_archive': False,
            'watchlists': False,
            'priority_refresh': False,
            'export_data': False
        }
    },
    'signal': {
        'name': 'Signal Clearance',
        'price_monthly': 490,  # 4.90€ بالسننت
        'price_yearly': 4900,  # 49.00€
        'stripe_price_id': 'price_signal_monthly',  # سيتم تحديثه لاحقاً
        'features': {
            '3d_globe': True,
            'military_tracking': True,
            'pulse_feed_24h': True,
            'market_overview': True,
            'ai_digest': True,
            'operator_chat': False,
            'unlimited_archive': False,
            'watchlists': True,
            'priority_refresh': False,
            'export_data': False,
            'archive_days': 30
        }
    },
    'strategic': {
        'name': 'Strategic Clearance',
        'price_monthly': 990,  # 9.90€
        'price_yearly': 9900,  # 99.00€
        'stripe_price_id': 'price_strategic_monthly',  # سيتم تحديثه لاحقاً
        'features': {
            '3d_globe': True,
            'military_tracking': True,
            'pulse_feed_24h': True,
            'market_overview': True,
            'ai_digest': True,
            'operator_chat': True,
            'unlimited_archive': True,
            'watchlists': True,
            'priority_refresh': True,
            'export_data': True
        }
    }
}


class SubscriptionService:
    """خدمة إدارة الاشتراكات"""
    
    @staticmethod
    async def create_checkout_session(user_id: str, plan: str, interval: str = 'monthly'):
        """إنشاء جلسة دفع Stripe"""
        try:
            plan_data = SUBSCRIPTION_PLANS.get(plan)
            if not plan_data:
                return None
            
            price = plan_data['price_monthly'] if interval == 'monthly' else plan_data['price_yearly']
            
            # في الإنتاج، استخدم price_id الحقيقي من Stripe
            # session = stripe.checkout.Session.create(
            #     success_url=f"{os.getenv('FRONTEND_URL')}/subscription/success?session_id={{CHECKOUT_SESSION_ID}}",
            #     cancel_url=f"{os.getenv('FRONTEND_URL')}/subscription/cancel",
            #     mode='subscription',
            #     line_items=[{
            #         'price': plan_data.get('stripe_price_id'),
            #         'quantity': 1
            #     }],
            #     customer_email=user_email,
            #     metadata={'user_id': user_id, 'plan': plan}
            # )
            
            # للاختبار: محاكاة الجلسة
            session = {
                'id': 'cs_test_' + user_id[:10],
                'url': f'/checkout/{plan}/{interval}',
                'amount': price
            }
            
            return session
        except Exception as e:
            logger.error(f"Error creating checkout session: {e}")
            return None
    
    @staticmethod
    async def handle_webhook(payload: dict, sig_header: str):
        """معالجة webhook من Stripe"""
        try:
            # التحقق من التوقيع
            # event = stripe.Webhook.construct_event(payload, sig_header, os.getenv('STRIPE_WEBHOOK_SECRET'))
            event = payload  # للاختبار
            
            if event['type'] == 'checkout.session.completed':
                session = event['data']['object']
                await SubscriptionService.activate_subscription(
                    user_id=session.get('metadata', {}).get('user_id'),
                    plan=session.get('metadata', {}).get('plan'),
                    stripe_subscription_id=session.get('subscription')
                )
            
            elif event['type'] == 'customer.subscription.deleted':
                subscription = event['data']['object']
                await SubscriptionService.cancel_subscription(
                    stripe_subscription_id=subscription['id']
                )
            
            return {'status': 'success'}
        except Exception as e:
            logger.error(f"Error handling webhook: {e}")
            return {'status': 'error', 'message': str(e)}
    
    @staticmethod
    async def activate_subscription(user_id: str, plan: str, stripe_subscription_id: str):
        """تفعيل الاشتراك للمستخدم"""
        try:
            import asyncpg
            import os
            
            conn = await asyncpg.connect(
                host=os.getenv('POSTGRES_HOST', 'postgres'),
                user=os.getenv('POSTGRES_USER', 'conflict_user'),
                password=os.getenv('POSTGRES_PASSWORD', 'conflict_pass_2024'),
                database=os.getenv('POSTGRES_DB', 'conflictradar')
            )
            
            # تحديث دور المستخدم
            await conn.execute("""
                UPDATE users 
                SET role = $1, updated_at = NOW()
                WHERE id = $2
            """, plan, user_id)
            
            # إضافة سجل الاشتراك
            await conn.execute("""
                INSERT INTO user_subscriptions (user_id, plan, stripe_subscription_id, start_date, end_date, status)
                VALUES ($1, $2, $3, NOW(), NOW() + INTERVAL '1 month', 'active')
                ON CONFLICT (user_id) DO UPDATE SET
                    plan = EXCLUDED.plan,
                    stripe_subscription_id = EXCLUDED.stripe_subscription_id,
                    start_date = EXCLUDED.start_date,
                    end_date = EXCLUDED.end_date,
                    status = 'active'
            """, user_id, plan, stripe_subscription_id)
            
            await conn.close()
            logger.info(f"Subscription activated for user {user_id}: {plan}")
            
        except Exception as e:
            logger.error(f"Error activating subscription: {e}")
    
    @staticmethod
    async def cancel_subscription(stripe_subscription_id: str):
        """إلغاء الاشتراك"""
        try:
            import asyncpg
            import os
            
            conn = await asyncpg.connect(
                host=os.getenv('POSTGRES_HOST', 'postgres'),
                user=os.getenv('POSTGRES_USER', 'conflict_user'),
                password=os.getenv('POSTGRES_PASSWORD', 'conflict_pass_2024'),
                database=os.getenv('POSTGRES_DB', 'conflictradar')
            )
            
            await conn.execute("""
                UPDATE user_subscriptions 
                SET status = 'cancelled', end_date = NOW()
                WHERE stripe_subscription_id = $1
            """, stripe_subscription_id)
            
            # إعادة المستخدم إلى الخطة المجانية
            await conn.execute("""
                UPDATE users 
                SET role = 'free', updated_at = NOW()
                WHERE id = (SELECT user_id FROM user_subscriptions WHERE stripe_subscription_id = $1)
            """, stripe_subscription_id)
            
            await conn.close()
            logger.info(f"Subscription cancelled: {stripe_subscription_id}")
            
        except Exception as e:
            logger.error(f"Error cancelling subscription: {e}")
    
    @staticmethod
    async def get_user_subscription(user_id: str) -> Dict[str, Any]:
        """الحصول على معلومات اشتراك المستخدم"""
        try:
            import asyncpg
            import os
            
            conn = await asyncpg.connect(
                host=os.getenv('POSTGRES_HOST', 'postgres'),
                user=os.getenv('POSTGRES_USER', 'conflict_user'),
                password=os.getenv('POSTGRES_PASSWORD', 'conflict_pass_2024'),
                database=os.getenv('POSTGRES_DB', 'conflictradar')
            )
            
            result = await conn.fetchrow("""
                SELECT u.role, us.plan, us.status, us.start_date, us.end_date
                FROM users u
                LEFT JOIN user_subscriptions us ON u.id = us.user_id AND us.status = 'active'
                WHERE u.id = $1
            """, user_id)
            
            await conn.close()
            
            if result:
                plan = result['plan'] or result['role'] or 'free'
                return {
                    'plan': plan,
                    'status': result['status'] or 'active',
                    'start_date': result['start_date'],
                    'end_date': result['end_date'],
                    'features': SUBSCRIPTION_PLANS.get(plan, SUBSCRIPTION_PLANS['free'])['features']
                }
            
            return {'plan': 'free', 'status': 'active', 'features': SUBSCRIPTION_PLANS['free']['features']}
            
        except Exception as e:
            logger.error(f"Error getting user subscription: {e}")
            return {'plan': 'free', 'status': 'active', 'features': SUBSCRIPTION_PLANS['free']['features']}
