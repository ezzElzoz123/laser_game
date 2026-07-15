/** @odoo-module **/

import { Component, onMounted, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { rpc } from "@web/core/network/rpc";

export class LaserDashboard extends Component {

    setup() {

        this.state = useState({

            loading: true,

            connected: false,

            running: false,

            timer: "00:00",

            winner: null,

            red: {
                score: 0,
                alive: 0,
                dead: 0,
                players: 0,
            },

            blue: {
                score: 0,
                alive: 0,
                dead: 0,
                players: 0,
            },

            leaderboard: [],

            events: [],

            mvp: null,

        });

        this.bus = useService("laser_bus");

        onMounted(async () => {

            // تحميل أول مرة فقط
            await this.refresh();

            // بعد كده أي تحديث هيجي من bus.bus
            this.bus.subscribe((payload) => {
                this.updateDashboard(payload);
            });

        });

    }

    // --------------------------------------------------

    updateDashboard(data) {

        this.state.loading = false;

        this.state.running = data.running;

        this.state.winner = data.winner;

        this.state.timer = data.timer || "00:00";

        this.state.red = data.statistics.red;

        this.state.blue = data.statistics.blue;

        this.state.leaderboard = data.leaderboard;

        this.state.events = data.events;

        this.state.mvp = data.mvp;

    }

    // --------------------------------------------------

    async refresh() {

        try {

            const data = await rpc(
                "/laser/api/dashboard",
                {}
            );

            this.updateDashboard(data);

        }

        catch (error) {

            console.error("Dashboard Error:", error);

        }

    }

    // --------------------------------------------------

    async startMatch() {

        try {

            await rpc("/laser/api/start", {

                minutes: 20,

                hp: 10,

                red_players: [1, 2, 3, 4, 5],

                blue_players: [6, 7, 8, 9, 10],

            });

        }

        catch (error) {

            console.error(error);

        }

    }

    // --------------------------------------------------

    async stopMatch() {

        try {

            await rpc("/laser/api/stop", {});

        }

        catch (error) {

            console.error(error);

        }

    }

}

LaserDashboard.template = "laser_game.Dashboard";

export default LaserDashboard;