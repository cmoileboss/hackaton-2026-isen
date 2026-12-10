/* État partagé de l'interface. */

export const state = {
  online: null,   // true / false une fois le backend contacté, null avant le premier contrôle
  busy: false,    // une question est en cours
};
