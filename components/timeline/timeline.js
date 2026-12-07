Component({
  properties: {
    items: { type: Array, value: [] }
  },
  methods: {
    onTap(e) {
      this.triggerEvent('itemtap', e.currentTarget.dataset);
    }
  }
});
