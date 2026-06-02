import { createRouter, createWebHashHistory } from 'vue-router'
import { isAuthenticated, verifyToken, logout } from '@/utils/helpers/auth'
import HomePage from '@/pages/home/HomePage.vue'
import LoginPage from '@/pages/LoginPage.vue'
import AdminLayout from '@/components/layout/AdminLayout.vue'
import PetManagePage from '@/pages/admin/PetManagePage.vue'
import AnnouncementManagePage from '@/pages/admin/AnnouncementManagePage.vue'
import AccountManagePage from '@/pages/admin/AccountManagePage.vue'
import MessageManagePage from '@/pages/admin/MessageManagePage.vue'
import InterfaceManagePage from '@/pages/admin/InterfaceManagePage.vue'

const router = createRouter({
    history: createWebHashHistory(),
    routes: [
        {
            path: '/',
            name: 'home',
            component: HomePage
        },
        {
            path: '/login',
            name: 'login',
            component: LoginPage
        },
        {
            path: '/admin',
            component: AdminLayout,
            redirect: '/admin/pets',
            children: [
                {
                    path: 'pets',
                    name: 'admin-pets',
                    component: PetManagePage
                },
                {
                    path: 'announcement',
                    name: 'admin-announcement',
                    component: AnnouncementManagePage
                },
                {
                    path: 'accounts',
                    name: 'admin-accounts',
                    component: AccountManagePage
                },
                {
                    path: 'messages',
                    name: 'admin-messages',
                    component: MessageManagePage
                },
                {
                    path: 'interface',
                    name: 'admin-interface',
                    component: InterfaceManagePage
                }
            ]
        }
    ]
})

router.beforeEach(async (to) => {
    if (to.path.startsWith('/admin')) {
        if (!isAuthenticated()) {
            return { name: 'login' }
        }
        const valid = await verifyToken()
        if (!valid) {
            logout()
            return { name: 'login' }
        }
    }
})

export default router