/** @odoo-module **/

import { registry } from "@web/core/registry";
import { rpc } from "@web/core/network/rpc";

export class LaserBusService {

    constructor(env) {

        this.env = env;

        this.bus = env.services.bus_service;

        this.callbacks = [];

    }

    //------------------------------------------------------

    start() {

        this.bus.addChannel("laser_dashboard");

        this.bus.addEventListener(

            "notification",

            this._onNotification.bind(this)

        );

    }

    //------------------------------------------------------

    stop() {

        this.bus.deleteChannel("laser_dashboard");

    }

    //------------------------------------------------------

    subscribe(callback) {

        this.callbacks.push(callback);

    }

    //------------------------------------------------------

    _onNotification(event) {

        const notifications = event.detail;

        for (const notification of notifications) {

            const { payload, type } = notification;

            if (type !== "dashboard_update") {

                continue;

            }

            this.callbacks.forEach(

                callback => callback(payload)

            );

        }

    }

}

registry.category("services").add(

    "laser_bus",

    {

        start(env) {

            const service = new LaserBusService(env);

            service.start();

            return service;

        },

    }

);