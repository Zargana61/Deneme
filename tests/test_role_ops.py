import os
import sys

# ensure project root on path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from adminpanel.services.role_service import RoleService, role_service

if __name__ == '__main__':
    print('Testing RoleService...')
    rs = role_service
    # list current roles
    roles_before = rs.get_all_roles(page=1, per_page=50)
    print('Roles before:', [r['RoleCode'] for r in roles_before.get('roles', [])])

    test_role = 'TEST_ROLE_42'
    print('Creating role:', test_role)
    ok = rs.create_role(test_role)
    print('create_role ok=', ok)

    roles_after = rs.get_all_roles(page=1, per_page=50)
    print('Roles after create contains test role:', any(r['RoleCode']==test_role for r in roles_after.get('roles', [])))

    new_name = test_role + '_RENAMED'
    print('Renaming role to:', new_name)
    ok = rs.rename_role(test_role, new_name)
    print('rename_role ok=', ok)

    roles_after_rename = rs.get_all_roles(page=1, per_page=50)
    print('Roles contains renamed:', any(r['RoleCode']==new_name for r in roles_after_rename.get('roles', [])))

    print('Deleting role:', new_name)
    ok = rs.delete_role(new_name)
    print('delete_role ok=', ok)

    roles_final = rs.get_all_roles(page=1, per_page=50)
    print('Final roles contain renamed:', any(r['RoleCode']==new_name for r in roles_final.get('roles', [])))
    print('Done')
