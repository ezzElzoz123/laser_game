# -*- coding: utf-8 -*-
{
    "name": "Laser Tag Game Management",
    "summary": "Manage laser-tag arenas, matches, teams, players and BLE "
               "equipment, linked to Sale Orders for invoicing and payment.",
    "version": "19.0.1.0.0",
    "category": "Services/Field Service",
    "author": "Your Company",
    "license": "LGPL-3",
    "depends": [
        "base",
        "mail",
        "bus",
        "sale_management",
    ],
    "data": [
        "security/laser_game_groups.xml",
        "security/ir.model.access.csv",

        "data/ir_sequence.xml",

        "views/laser_arena.xml",
        "views/laser_bridge.xml",
        "views/laser_device.xml",
        "views/laser_team.xml",
        "views/laser_player.xml",
        "views/laser_match.xml",
        "views/sale_order.xml",
        "views/menu.xml",
    ],
    # "assets": {
    #     "web.assets_backend": [
    #         "laser_game/static/src/js/services/bus_service.js",
    #         "laser_game/static/src/js/dashboard.js",
    #         "laser_game/static/src/xml/dashboard.xml",
    #         "laser_game/static/src/scss/dashboard.scss",
    #     ],
    # },
    "external_dependencies": {
        "python": ["bleak"],
    },
    "installable": True,
    "application": True,
    'auto_install': False,
}
