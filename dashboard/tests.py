from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from decimal import Decimal
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.models import User

from .models import CustomerType, Customer, Sale, Expense

class DashboardAPITests(APITestCase):

    def setUp(self):
        # Create superuser manager
        self.manager_user = User.objects.create_superuser(username='admin', email='admin@admin.com', password='adminpassword')
        self.client.force_authenticate(user=self.manager_user)

        # Create Customer Types
        self.shops_type = CustomerType.objects.create(name='Shops')
        self.dist_type = CustomerType.objects.create(name='Distributors')

        # Create Customers
        self.customer1 = Customer.objects.create(
            name='Alingal Traders',
            custom_id='FT-8821',
            phone='+919876543210',
            customer_type=self.shops_type
        )
        self.customer2 = Customer.objects.create(
            name='Frozen Express',
            custom_id='FT-8110',
            phone='+919447767890',
            customer_type=self.dist_type
        )

        # Create Sales (Paid, Pending, Overdue)
        # Outstanding dues for customer1: $2,500.00
        self.sale1 = Sale.objects.create(
            date=timezone.localdate(),
            customer=self.customer1,
            quantity=100,
            unit_type='Bags',
            unit_price=Decimal('25.00'),
            payment_status='Pending'
        )
        # Paid sale for customer2
        self.sale2 = Sale.objects.create(
            date=timezone.localdate() - timedelta(days=1),
            customer=self.customer2,
            quantity=200,
            unit_type='Kg',
            unit_price=Decimal('20.00'),
            payment_status='Paid'
        )

        # Create Expenses
        self.expense1 = Expense.objects.create(
            date=timezone.localdate(),
            amount=Decimal('15200.00'),
            category='Fuel',
            description='Generator fuel'
        )

    def test_customer_list_and_details(self):
        url = reverse('customer-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        
        # Verify custom outstanding balance property serialization
        customer1_data = next(c for c in response.data if c['id'] == self.customer1.id)
        self.assertEqual(float(customer1_data['total_outstanding_balance']), 2500.00)

    def test_customer_filtering_by_balance_status(self):
        url = reverse('customer-list')
        
        # Filter for active balance (should return customer1 only)
        response = self.client.get(url, {'balance_status': 'active'})
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['id'], self.customer1.id)

        # Filter for cleared balance (should return customer2 only)
        response = self.client.get(url, {'balance_status': 'cleared'})
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['id'], self.customer2.id)

    def test_quick_add_sale(self):
        url = reverse('sale-list')
        data = {
            'customer': self.customer1.id,
            'quantity': 50,
            'unit_type': 'Bags',
            'unit_price': '20.00',
            'payment_status': 'Pending'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(float(response.data['total_amount']), 1000.00)

    def test_quick_add_expense(self):
        url = reverse('expense-list')
        data = {
            'amount': '3500.00',
            'category': 'Electricity',
            'description': 'Main cold room electricity charges'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Expense.objects.count(), 2)

    def test_dashboard_overview(self):
        url = reverse('dashboard-overview')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify overview aggregates structure
        self.assertIn('metrics', response.data)
        self.assertIn('trend_30_days', response.data)
        self.assertIn('recent_activity', response.data)
        
        metrics = response.data['metrics']
        self.assertEqual(metrics['total_outstanding_receivables'], 2500.00)
        self.assertEqual(metrics['total_expenses_current_month'], 15200.00)
        self.assertEqual(metrics['total_revenue_current_month'], 6500.00) # $2500 + $4000

    def test_quick_add_context(self):
        url = reverse('dashboard-quick-add')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify structure
        self.assertIn('recent_customers', response.data)
        self.assertIn('customer_lookup', response.data)
        self.assertIn('expense_categories', response.data)
        self.assertIn('unit_types', response.data)

    def test_customer_user_auto_creation_and_deletion(self):
        # Test creation of user account when customer is added with email
        new_customer = Customer.objects.create(
            name='Test Shop',
            custom_id='FT-TEST1',
            email='testshop@email.com',
            customer_type=self.shops_type
        )
        self.assertIsNotNone(new_customer.user)
        self.assertEqual(new_customer.user.username, 'testshop@email.com')
        # Verify password check (password should be the shop name)
        self.assertTrue(new_customer.user.check_password('Test Shop'))
        
        # Test edit - email removal
        new_customer.email = ''
        new_customer.save()
        
        # User account should be deleted
        self.assertFalse(User.objects.filter(username='testshop@email.com').exists())

    def test_customer_confidentiality_restrictions(self):
        # Create a customer with email (triggers user creation)
        customer_shop = Customer.objects.create(
            name='Polar Express',
            custom_id='FT-POLAR',
            email='polar@email.com',
            customer_type=self.shops_type
        )
        customer_user = customer_shop.user
        
        # Authenticate client as this customer
        self.client.force_authenticate(user=customer_user)
        
        # 1. Customer should not see expenses (403 Forbidden)
        url_expenses = reverse('expense-list')
        response = self.client.get(url_expenses)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        
        # 2. Customer should only see their own customer profile
        url_customers = reverse('customer-list')
        response = self.client.get(url_customers)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should only see 1 customer (Polar Express)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['id'], customer_shop.id)
        
        # 3. Customer should only see their own sales logs
        # Create a sale for this customer
        Sale.objects.create(
            date=timezone.localdate(),
            customer=customer_shop,
            quantity=50,
            unit_type='Bags',
            unit_price=Decimal('20.00'),
            payment_status='Pending'
        )
        
        url_sales = reverse('sale-list')
        response = self.client.get(url_sales)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should only return the 1 sale we just created, not the ones from setUp
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['customer'], customer_shop.id)
        
        # 4. Customer should get custom dashboard overview
        url_overview = reverse('dashboard-overview')
        response = self.client.get(url_overview)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['metrics']['total_outstanding_receivables'], 1000.00) # 50 * 20
        self.assertEqual(response.data['metrics']['total_revenue_current_month'], 0.00) # Hidden
        self.assertEqual(response.data['metrics']['total_expenses_current_month'], 0.00) # Hidden

    def test_health_check_endpoint(self):
        self.client.force_authenticate(user=None)
        url = reverse('api-health')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {'status': 'ok'})

    def test_create_customer_defaults_customer_type(self):
        url = reverse('customer-list')
        response = self.client.post(url, {
            'name': 'Coastal Ice Depot',
            'custom_id': 'FT-9991',
            'phone': '+91 90000 11111'
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['customer_type'], self.shops_type.id)

    def test_login_and_sale_status_update(self):
        self.client.force_authenticate(user=None)
        current_user_url = reverse('api-current-user')
        unauth_resp = self.client.get(current_user_url)
        self.assertEqual(unauth_resp.status_code, status.HTTP_401_UNAUTHORIZED)

        login_url = reverse('api-login')
        login_resp = self.client.post(login_url, {
            'username': 'admin',
            'password': 'adminpassword'
        }, format='json')
        self.assertEqual(login_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(login_resp.data['role'], 'manager')
        self.assertIn('csrftoken', login_resp.cookies)

        auth_user_resp = self.client.get(current_user_url)
        self.assertEqual(auth_user_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(auth_user_resp.data['username'], 'admin')

        sale_url = reverse('sale-detail', args=[self.sale1.id])
        patch_resp = self.client.patch(sale_url, {'payment_status': 'Paid'}, format='json')
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.sale1.refresh_from_db()
        self.assertEqual(self.sale1.payment_status, 'Paid')

    def test_profile_settings_update_and_password_change(self):
        self.client.force_authenticate(user=None)
        profile_url = reverse('api-profile')
        unauth = self.client.patch(profile_url, {'username': 'Frozen'}, format='json')
        self.assertEqual(unauth.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.manager_user)
        bad_pw = self.client.patch(profile_url, {
            'current_password': 'wrong',
            'new_password': 'newpassword123'
        }, format='json')
        self.assertEqual(bad_pw.status_code, status.HTTP_400_BAD_REQUEST)

        ok = self.client.patch(profile_url, {
            'username': 'Frozen',
            'email': 'frozen@frozentrue.com',
            'first_name': 'Frozen',
            'last_name': 'Manager',
            'current_password': 'adminpassword',
            'new_password': 'frozen@alingal'
        }, format='json')
        self.assertEqual(ok.status_code, status.HTTP_200_OK)
        self.assertEqual(ok.data['username'], 'Frozen')
        self.manager_user.refresh_from_db()
        self.assertEqual(self.manager_user.username, 'Frozen')
        self.assertTrue(self.manager_user.check_password('frozen@alingal'))
